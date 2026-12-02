from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import sqlite3

import pytest

from quantsight.data import MarketDataStore, NoMarketDataError
from quantsight.provider import Bar, MarketDataError, MarketRows


WED = date(2026, 11, 25)
FRI = date(2026, 11, 27)
MON = date(2026, 11, 30)
FRI_BEFORE_PUBLICATION = datetime(2026, 11, 27, 19, tzinfo=timezone.utc)
FRI_PUBLISHED = datetime(2026, 11, 28, 1, 15, tzinfo=timezone.utc)
MON_PUBLISHED = datetime(2026, 12, 1, 2, tzinfo=timezone.utc)


class Provider:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []

    def fetch(self, symbols, start, end, *, now):
        self.calls.append((symbols, start, end))
        reply = next(self.responses)
        if isinstance(reply, Exception):
            raise reply
        return reply


def rows(*days, symbols=("AAPL", "SPY")):
    return MarketRows(tuple(Bar(symbol, day, 100, 110, 90, 105, 1200)
                            for symbol in symbols for day in days))


def test_cache_reuses_coverage_and_fetches_only_newly_eligible_sessions(tmp_path):
    provider = Provider(rows(WED), rows(FRI))
    database = tmp_path / "market.sqlite"
    store = MarketDataStore(database, provider)
    first = store.load(" aapl ", WED, FRI, now=FRI_BEFORE_PUBLICATION)
    same = MarketDataStore(database, provider).load("AAPL", WED, FRI, now=FRI_BEFORE_PUBLICATION)
    assert same.snapshot_id == first.snapshot_id
    assert same.latest_available_dates == {"AAPL": WED, "SPY": WED}
    assert provider.calls == [(('AAPL', 'SPY'), WED, WED)]

    expanded = store.load("AAPL", WED, FRI, now=FRI_PUBLISHED)
    assert provider.calls[-1] == (("AAPL", "SPY"), FRI, FRI)
    assert expanded.snapshot_id != first.snapshot_id
    assert expanded.latest_available_dates == {"AAPL": FRI, "SPY": FRI}
    assert expanded.fetched_at == FRI_PUBLISHED
    assert expanded.missing_sessions == {"AAPL": (), "SPY": ()}


def test_refresh_failure_preserves_previous_data_and_fetch_time(tmp_path):
    provider = Provider(rows(WED), MarketDataError("Alpaca connection timed out."), rows(FRI))
    store = MarketDataStore(tmp_path / "market.sqlite", provider)
    first = store.load("AAPL", WED, FRI, now=FRI_BEFORE_PUBLICATION)
    stale = store.load("AAPL", WED, FRI, now=FRI_PUBLISHED)
    assert stale.snapshot_id == first.snapshot_id
    assert stale.fetched_at == first.fetched_at
    assert stale.refresh_error == "Alpaca connection timed out."
    assert stale.missing_sessions == {"AAPL": (FRI,), "SPY": (FRI,)}
    recovered = store.load("AAPL", WED, FRI, now=FRI_PUBLISHED)
    assert recovered.refresh_error is None and recovered.latest_available_dates["AAPL"] == FRI


def test_failed_later_range_cannot_replace_the_previous_snapshot(tmp_path):
    provider = Provider(rows(FRI), rows(WED), MarketDataError("Alpaca denied access."))
    store = MarketDataStore(tmp_path / "market.sqlite", provider)
    old = store.load("AAPL", FRI, FRI, now=FRI_PUBLISHED)
    stale = store.load("AAPL", WED, MON, now=MON_PUBLISHED)
    assert stale.snapshot_id == old.snapshot_id
    assert stale.missing_sessions == {"AAPL": (WED, MON), "SPY": (WED, MON)}
    assert provider.calls[-2:] == [(('AAPL', 'SPY'), WED, WED), (('AAPL', 'SPY'), MON, MON)]


def test_missing_bars_are_throttled_then_retried_without_refetching_other_symbols(tmp_path):
    provider = Provider(rows(WED, FRI, symbols=("SPY",)), rows(WED, symbols=("AAPL",)),
                        rows(FRI, symbols=("AAPL",)))
    store = MarketDataStore(tmp_path / "market.sqlite", provider)
    store.load("SPY", WED, FRI, now=FRI_PUBLISHED)
    partial = store.load("AAPL", WED, FRI, now=FRI_PUBLISHED)
    assert partial.missing_sessions == {"AAPL": (FRI,), "SPY": ()}
    store.load("AAPL", WED, FRI, now=FRI_PUBLISHED + timedelta(minutes=1))
    assert len(provider.calls) == 2
    recovered = store.load("AAPL", WED, FRI, now=MON_PUBLISHED)
    assert provider.calls[-1] == (("AAPL",), FRI, FRI)
    assert recovered.missing_sessions == {"AAPL": (), "SPY": ()}


def test_invalid_or_empty_ranges_report_errors_without_requests(tmp_path):
    provider = Provider()
    store = MarketDataStore(tmp_path / "market.sqlite", provider)
    with pytest.raises(ValueError, match="Unsupported ticker"):
        store.load("ZZINVALID", WED, FRI, now=FRI_PUBLISHED)
    with pytest.raises(NoMarketDataError, match="completed"):
        store.load("AAPL", FRI, FRI, now=FRI_BEFORE_PUBLICATION)
    with pytest.raises(NoMarketDataError, match="AAPL, SPY"):
        store.load("AAPL", WED, FRI, now=FRI_PUBLISHED, refresh=False)
    assert provider.calls == []


def test_manual_refresh_can_replace_a_corrected_bar(tmp_path):
    correction = MarketRows((Bar("AAPL", WED, 100, 110, 90, 106, 1200),))
    provider = Provider(rows(WED), correction)
    store = MarketDataStore(tmp_path / "market.sqlite", provider)
    original = store.load("AAPL", WED, WED, now=FRI_PUBLISHED)
    revised = store.load("AAPL", WED, WED, now=MON_PUBLISHED, force=True)
    assert revised.snapshot_id != original.snapshot_id
    assert {bar.symbol: bar.close for bar in revised.rows.bars} == {"AAPL": 106, "SPY": 105}


def test_batch_refresh_fetches_new_stocks_together_and_reuses_spy(tmp_path):
    new_tickers = ("MSFT", "NVDA", "AMZN", "TSLA")
    provider = Provider(rows(WED), rows(WED, symbols=new_tickers))
    store = MarketDataStore(tmp_path / "market.sqlite", provider)
    store.load("AAPL", WED, WED, now=FRI_PUBLISHED)
    coverage = store.refresh_many(("AAPL", *new_tickers), WED, WED, now=FRI_PUBLISHED)
    assert provider.calls == [(('AAPL', 'SPY'), WED, WED), (new_tickers, WED, WED)]
    assert list(coverage) == ["AAPL", *new_tickers, "SPY"]
    assert all(row.bars == 1 and row.latest == WED and row.missing == 0 for row in coverage.values())
    assert store.load("NVDA", WED, WED, now=FRI_PUBLISHED, refresh=False).ticker == "NVDA"


def test_bars_and_splits_use_the_same_read_transaction(tmp_path, monkeypatch):
    database = tmp_path / "market.sqlite"
    store = MarketDataStore(database, Provider(rows(WED)))
    original = store.load("AAPL", WED, WED, now=FRI_PUBLISHED)
    connect = sqlite3.connect

    def write_correction():
        with closing(connect(database)) as writer, writer:
            writer.execute("UPDATE bars SET close=106 WHERE symbol='AAPL'")
            writer.execute("INSERT INTO splits VALUES ('new', 'AAPL', ?, ?, 2)",
                           (WED.isoformat(), WED.isoformat()))

    def traced_connect(*args, **kwargs):
        reader = connect(*args, **kwargs)
        reader.set_trace_callback(lambda sql: write_correction()
                                  if "SELECT id, symbol, session" in sql else None)
        return reader

    with closing(connect(database)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
    with monkeypatch.context() as patch:
        patch.setattr("quantsight.data.sqlite3.connect", traced_connect)
        during = store.load("AAPL", WED, WED, now=MON_PUBLISHED, refresh=False)

    assert during.snapshot_id == original.snapshot_id
    revised = store.load("AAPL", WED, WED, now=MON_PUBLISHED, refresh=False)
    assert revised.snapshot_id != original.snapshot_id
    assert revised.rows.splits[0].id == "new"
    assert revised.rows.bars[0].close == 106
