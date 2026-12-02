"""SQLite cache for completed daily stock and market proxy observations."""

from collections.abc import Iterator
from contextlib import closing
from dataclasses import astuple, dataclass
from datetime import date, datetime, timedelta
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Protocol

from quantsight.provider import (
    MARKET_PROXY,
    AlpacaProvider,
    Bar,
    MarketDataError,
    MarketRows,
    Split,
    normalize_ticker,
)
from quantsight.sessions import NEW_YORK, completed_sessions, sessions, utc_time


MISSING_BAR_RETRY = timedelta(hours=12)
SCHEMA = """
CREATE TABLE IF NOT EXISTS bars (
    symbol TEXT NOT NULL, session TEXT NOT NULL,
    open REAL NOT NULL, high REAL NOT NULL, low REAL NOT NULL,
    close REAL NOT NULL, volume INTEGER NOT NULL, fetched_at TEXT NOT NULL,
    PRIMARY KEY (symbol, session)
);
CREATE TABLE IF NOT EXISTS coverage (
    symbol TEXT NOT NULL, session TEXT NOT NULL, checked_at TEXT NOT NULL,
    PRIMARY KEY (symbol, session)
);
CREATE TABLE IF NOT EXISTS splits (
    id TEXT PRIMARY KEY, symbol TEXT NOT NULL, session TEXT NOT NULL,
    processed_on TEXT NOT NULL, ratio REAL NOT NULL
);
"""


class NoMarketDataError(MarketDataError):
    """The selected range has no usable stock or proxy observations."""


class MarketProvider(Protocol):
    def fetch(self, symbols: tuple[str, ...], start: date, end: date,
              *, now: datetime) -> MarketRows: ...


@dataclass(frozen=True)
class MarketSnapshot:
    ticker: str
    start: date
    end: date
    as_of: datetime
    rows: MarketRows
    snapshot_id: str
    fetched_at: datetime
    latest_available_dates: dict[str, date]
    missing_sessions: dict[str, tuple[date, ...]]
    refresh_error: str | None = None


@dataclass(frozen=True)
class CacheCoverage:
    bars: int
    latest: date | None
    missing: int


class MarketDataStore:
    def __init__(self, database: Path | str, provider: MarketProvider | None = None):
        self._database = Path(database)
        self._provider = provider if provider is not None else AlpacaProvider()

    def load(self, ticker: str, start: date, end: date, *, now: datetime,
             refresh: bool = True, force: bool = False) -> MarketSnapshot:
        """Load the ticker and SPY. Force refresh explicitly rechecks cached dates."""
        ticker = normalize_ticker(ticker)
        if force and not refresh:
            raise ValueError("A forced refresh requires refresh to be enabled.")

        now = utc_time(now)
        symbols = tuple(dict.fromkeys((ticker, MARKET_PROXY)))
        eligible = tuple(completed_sessions(sessions(start, end), now).index)
        if not eligible:
            raise NoMarketDataError("The range has no completed and published trading sessions.")

        self._database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self._database)) as connection:
            connection.executescript(SCHEMA)
            error = None
            if refresh:
                try:
                    self._refresh(connection, symbols, eligible, now, force)
                except MarketDataError as failure:
                    error = str(failure)
            with connection:
                connection.execute("BEGIN")
                return _snapshot(connection, ticker, symbols, eligible, start, end, now, error)

    def refresh_many(self, tickers: tuple[str, ...], start: date, end: date, *, now: datetime
                     ) -> dict[str, CacheCoverage]:
        """Refresh missing sessions in one batch, including the shared market proxy."""
        if not tickers:
            raise ValueError("Choose at least one ticker to refresh.")
        symbols = tuple(dict.fromkeys((*(normalize_ticker(ticker) for ticker in tickers), MARKET_PROXY)))
        now = utc_time(now)
        eligible = tuple(completed_sessions(sessions(start, end), now).index)
        if not eligible:
            raise NoMarketDataError("The range has no completed and published trading sessions.")
        self._database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self._database)) as connection:
            connection.executescript(SCHEMA)
            self._refresh(connection, symbols, eligible, now, force=False)
            clause, params = _scope(symbols, eligible)
            counts = {symbol: (bars, date.fromisoformat(latest)) for symbol, bars, latest in connection.execute(
                f"SELECT symbol, count(*), max(session) FROM bars WHERE {clause} GROUP BY symbol", params,
            )}
        return {symbol: CacheCoverage(*counts.get(symbol, (0, None)), len(eligible) - counts.get(symbol, (0, None))[0])
                for symbol in symbols}

    def _refresh(self, connection: sqlite3.Connection, symbols: tuple[str, ...],
                 eligible: tuple[date, ...], now: datetime, force: bool) -> None:
        state = _cache_state(connection, symbols, eligible)
        ranges: dict[tuple[date, ...], list[str]] = {}
        for symbol in symbols:
            for dates in _uncached_ranges(symbol, eligible, state, now, force):
                ranges.setdefault(dates, []).append(symbol)
        if not ranges:
            return

        stamp = now.isoformat()
        bar_updates = []
        split_updates = []
        coverage_updates = []
        for dates, requested in sorted(ranges.items()):
            batch = self._provider.fetch(tuple(requested), dates[0], dates[-1], now=now)
            if (batch.source, batch.feed) != ("Alpaca", "sip"):
                raise MarketDataError("Cached and requested bars must use the same Alpaca SIP feed.")
            expected = set(dates)
            for bar in batch.bars:
                if bar.symbol not in requested or bar.session not in expected:
                    raise MarketDataError("The provider returned bars outside the requested sessions.")
                bar_updates.append((*astuple(bar), stamp))
            for event in batch.splits:
                if event.symbol not in requested:
                    raise MarketDataError("The provider returned a split for an unrequested ticker.")
                split_updates.append(astuple(event))
            coverage_updates.extend((symbol, day, stamp) for symbol in requested for day in dates)

        # Publish a batch only after all of its ranges and pages succeed.
        with connection:
            connection.executemany("""
                INSERT INTO bars VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol, session) DO UPDATE SET
                    open=excluded.open, high=excluded.high, low=excluded.low,
                    close=excluded.close, volume=excluded.volume, fetched_at=excluded.fetched_at
                WHERE excluded.fetched_at >= bars.fetched_at
                """, [(symbol, day.isoformat(), *values) for symbol, day, *values in bar_updates])
            connection.executemany("""
                INSERT INTO splits VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    symbol=excluded.symbol, session=excluded.session,
                    processed_on=excluded.processed_on, ratio=excluded.ratio
                WHERE excluded.processed_on >= splits.processed_on
                """, [(row_id, symbol, day.isoformat(), processed.isoformat(), ratio)
                      for row_id, symbol, day, processed, ratio in split_updates])
            connection.executemany("""
                INSERT INTO coverage VALUES (?, ?, ?)
                ON CONFLICT(symbol, session) DO UPDATE SET checked_at=excluded.checked_at
                WHERE excluded.checked_at >= coverage.checked_at
                """, [(symbol, day.isoformat(), checked) for symbol, day, checked in coverage_updates])


def _scope(symbols: tuple[str, ...], eligible: tuple[date, ...]) -> tuple[str, tuple[str, ...]]:
    placeholders = ",".join("?" for _ in symbols)
    clause = f"symbol IN ({placeholders}) AND session BETWEEN ? AND ?"
    return clause, (*symbols, eligible[0].isoformat(), eligible[-1].isoformat())


def _cache_state(connection: sqlite3.Connection, symbols: tuple[str, ...],
                 eligible: tuple[date, ...]) -> dict[tuple[str, date], tuple[bool, datetime]]:
    clause, params = _scope(symbols, eligible)
    rows = connection.execute(f"""
        SELECT symbol, session, bars.close IS NOT NULL, checked_at
        FROM coverage LEFT JOIN bars USING (symbol, session)
        WHERE {clause}
        """, params)
    return {(symbol, date.fromisoformat(day)): (bool(present), datetime.fromisoformat(checked))
            for symbol, day, present, checked in rows}


def _uncached_ranges(symbol: str, eligible: tuple[date, ...],
                     state: dict[tuple[str, date], tuple[bool, datetime]],
                     now: datetime, force: bool) -> Iterator[tuple[date, ...]]:
    since = now - MISSING_BAR_RETRY
    pending: list[date] = []
    for day in eligible:
        cached = state.get((symbol, day))
        if force or cached is None or (not cached[0] and cached[1] <= since):
            pending.append(day)
        elif pending:
            yield tuple(pending)
            pending.clear()
    if pending:
        yield tuple(pending)


def _snapshot(connection: sqlite3.Connection, ticker: str, symbols: tuple[str, ...],
              eligible: tuple[date, ...], start: date, end: date, now: datetime,
              error: str | None) -> MarketSnapshot:
    clause, params = _scope(symbols, eligible)
    allowed = set(eligible)
    rows = connection.execute(f"""
        SELECT symbol, session, open, high, low, close, volume, fetched_at
        FROM bars WHERE {clause} ORDER BY symbol, session
        """, params)
    bars: list[Bar] = []
    dates: dict[str, list[date]] = {symbol: [] for symbol in symbols}
    fetched_times: list[datetime] = []
    for symbol, session, opened, high, low, close, volume, stamp in rows:
        day = date.fromisoformat(session)
        if day in allowed:
            bars.append(Bar(symbol, day, opened, high, low, close, volume))
            dates[symbol].append(day)
            fetched_times.append(datetime.fromisoformat(stamp))
    missing_symbols = [symbol for symbol, days in dates.items() if not days]
    if missing_symbols:
        details = f" {error}" if error else ""
        raise NoMarketDataError(f"No completed market bars for {', '.join(missing_symbols)}.{details}")

    split_rows = connection.execute(f"""
        SELECT id, symbol, session, processed_on, ratio FROM splits
        WHERE {clause} AND processed_on <= ? ORDER BY symbol, session, id
        """, (*params, now.astimezone(NEW_YORK).date().isoformat()))
    splits = tuple(Split(event, symbol, date.fromisoformat(day), date.fromisoformat(known), ratio)
                   for event, symbol, day, known, ratio in split_rows)
    market_rows = MarketRows(tuple(bars), splits)
    fingerprint = json.dumps(astuple(market_rows), default=str, separators=(",", ":"))
    return MarketSnapshot(
        ticker=ticker, start=start, end=end, as_of=now, rows=market_rows,
        snapshot_id=hashlib.sha256(fingerprint.encode()).hexdigest(),
        fetched_at=max(fetched_times),
        latest_available_dates={symbol: days[-1] for symbol, days in dates.items()},
        missing_sessions={symbol: tuple(sorted(allowed.difference(days))) for symbol, days in dates.items()},
        refresh_error=error,
    )
