"""Authenticated Alpaca historical bars and split events."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time
from math import isfinite
import os
from time import sleep
from time import time as epoch_time

import requests

from quantsight.sessions import NEW_YORK, completed_sessions, sessions, utc_time


STOCK_NAMES = {"AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "NVIDIA", "AMZN": "Amazon", "TSLA": "Tesla"}
SUPPORTED_TICKERS = (*STOCK_NAMES, "JPM", "XOM", "SPY")
MARKET_PROXY = "SPY"
HISTORY_START = date(2016, 1, 1)
DATA_HOST = "https://data.alpaca.markets"
REQUEST_ATTEMPTS = 3
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class MarketDataError(RuntimeError):
    """A market data request failed or returned unsafe data."""


@dataclass(frozen=True)
class Bar:
    symbol: str
    session: date
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass(frozen=True)
class Split:
    id: str
    symbol: str
    session: date
    processed_on: date
    ratio: float


@dataclass(frozen=True)
class MarketRows:
    bars: tuple[Bar, ...]
    splits: tuple[Split, ...] = ()
    source: str = "Alpaca"
    feed: str = "sip"


def normalize_ticker(ticker: str) -> str:
    symbol = ticker.strip().upper()
    if symbol not in SUPPORTED_TICKERS:
        raise ValueError(f"Unsupported ticker. Choose one of {', '.join(SUPPORTED_TICKERS)}.")
    return symbol


class AlpacaProvider:
    def __init__(self, key_id: str | None = None, secret_key: str | None = None,
                 *, session: requests.Session | None = None):
        self._key_id = key_id
        self._secret_key = secret_key
        self._session = session if session is not None else requests.Session()
        if session is None:
            self._session.trust_env = False

    def fetch(self, symbols: tuple[str, ...], start: date, end: date,
              *, now: datetime) -> MarketRows:
        symbols = tuple(dict.fromkeys(normalize_ticker(symbol) for symbol in symbols))
        if not symbols:
            raise ValueError("Choose at least one ticker.")

        now = utc_time(now)
        schedule = completed_sessions(sessions(start, end), now)
        if schedule.empty:
            return MarketRows(())

        headers = self._auth_headers()
        query = {
            "symbols": ",".join(symbols), "start": _midnight(schedule.index[0]),
            "end": _midnight(schedule.index[-1]), "timeframe": "1Day",
            "feed": "sip", "adjustment": "raw", "asof": "-", "limit": 10000,
        }
        bars: dict[tuple[str, date], Bar] = {}
        for page in self._pages("/v2/stocks/bars", query, "bars", headers):
            for symbol, records in page.items():
                if symbol not in symbols or not isinstance(records, list):
                    raise MarketDataError("Alpaca returned invalid bar groups.")
                for record in records:
                    bar = _parse_bar(symbol, record)
                    if bar.session not in schedule.index:
                        raise MarketDataError("Alpaca returned a bar outside the completed session range.")
                    key = (symbol, bar.session)
                    if key in bars and bars[key] != bar:
                        raise MarketDataError("Alpaca returned conflicting bars for a session.")
                    bars[key] = bar

        splits = self._splits(symbols, min(start, HISTORY_START), now, headers)
        return MarketRows(tuple(bars[key] for key in sorted(bars)), splits)

    def _auth_headers(self) -> dict[str, str]:
        key_id = self._key_id or os.environ.get("APCA_API_KEY_ID")
        secret = self._secret_key or os.environ.get("APCA_API_SECRET_KEY")
        if not key_id or not secret:
            raise MarketDataError(
                "Alpaca credentials are required. Set APCA_API_KEY_ID and APCA_API_SECRET_KEY."
            )
        return {"APCA-API-KEY-ID": key_id, "APCA-API-SECRET-KEY": secret}

    def _splits(self, symbols: tuple[str, ...], start: date, now: datetime,
                headers: dict[str, str]) -> tuple[Split, ...]:
        through = now.astimezone(NEW_YORK).date()
        params = {
            "symbols": ",".join(symbols), "types": "forward_split,reverse_split",
            "start": start.isoformat(), "end": through.isoformat(), "limit": 1000,
        }
        events: dict[str, Split] = {}
        for page in self._pages("/v1/corporate-actions", params, "corporate_actions", headers):
            for kind in ("forward_splits", "reverse_splits"):
                records = page.get(kind, [])
                if not isinstance(records, list):
                    raise MarketDataError("Alpaca returned invalid split groups.")
                for record in records:
                    split = _parse_split(record)
                    if split.symbol not in symbols or split.processed_on > through:
                        raise MarketDataError("Alpaca returned a split outside the requested range.")
                    if split.id in events and events[split.id] != split:
                        raise MarketDataError("Alpaca returned conflicting records for a split.")
                    events[split.id] = split
        return tuple(sorted(events.values(), key=lambda split: (split.symbol, split.session, split.id)))

    def _pages(self, path: str, params: dict, field: str,
               headers: dict[str, str]) -> Iterator[dict]:
        seen: set[str] = set()
        while True:
            payload = self._request(path, params, headers)
            group = payload.get(field)
            if group is None and field in payload:
                group = {}
            if not isinstance(group, dict):
                raise MarketDataError(f"Alpaca returned an invalid {field} response.")
            yield group
            token = payload.get("next_page_token")
            if token is None:
                return
            if not isinstance(token, str) or not token or token in seen:
                raise MarketDataError("Alpaca returned an invalid pagination token.")
            seen.add(token)
            params = {**params, "page_token": token}

    def _request(self, path: str, params: dict, headers: dict[str, str]) -> dict:
        for attempt in range(REQUEST_ATTEMPTS):
            try:
                response = self._session.get(
                    DATA_HOST + path, params=params, headers=headers,
                    timeout=(5, 20), allow_redirects=False,
                )
            except (requests.ConnectionError, requests.Timeout):
                error = "Alpaca connection timed out or could not be reached."
                delay = 2 ** attempt
            except requests.RequestException:
                raise MarketDataError("Alpaca request could not be sent.") from None
            else:
                status = response.status_code
                if status == 200:
                    try:
                        payload = response.json()
                    except ValueError:
                        raise MarketDataError("Alpaca returned unreadable JSON.") from None
                    if not isinstance(payload, dict):
                        raise MarketDataError("Alpaca returned an invalid response.")
                    return payload
                if status == 401:
                    raise MarketDataError("Alpaca rejected the credentials (HTTP 401).")
                if status == 403:
                    raise MarketDataError("Alpaca denied access to this historical feed (HTTP 403).")
                if status not in RETRYABLE_STATUS:
                    raise MarketDataError(f"Alpaca request failed (HTTP {status}).")
                error = ("Alpaca rate limit reached (HTTP 429). Try again later."
                         if status == 429 else f"Alpaca is temporarily unavailable (HTTP {status}).")
                retry_after = response.headers.get("Retry-After", "")
                reset = response.headers.get("X-RateLimit-Reset", "")
                delay = 2 ** attempt
                if retry_after.isascii() and retry_after.isdecimal():
                    delay = int(retry_after)
                elif status == 429 and reset.isascii() and reset.isdecimal():
                    delay = max(delay, int(reset) - epoch_time())

            if attempt == REQUEST_ATTEMPTS - 1 or delay > 5:
                raise MarketDataError(error)
            sleep(delay)


def _midnight(day: date) -> str:
    return datetime.combine(day, time.min, NEW_YORK).isoformat()


def _parse_bar(symbol: str, record: dict) -> Bar:
    try:
        stamp = datetime.fromisoformat(record["t"])
        if stamp.utcoffset() is None:
            raise ValueError
        opened, high, low, close = (float(record[name]) for name in ("o", "h", "l", "c"))
        volume = record["v"]
        if not all(isfinite(price) and price > 0 for price in (opened, high, low, close)):
            raise ValueError
        if not low <= min(opened, close) <= max(opened, close) <= high:
            raise ValueError
        if type(volume) is not int or volume < 0:
            raise ValueError
    except (KeyError, TypeError, ValueError, OverflowError):
        raise MarketDataError("Alpaca returned invalid OHLCV data.") from None
    return Bar(symbol, stamp.astimezone(NEW_YORK).date(), opened, high, low, close, volume)


def _parse_split(record: dict) -> Split:
    try:
        ratio = float(record["new_rate"]) / float(record["old_rate"])
        symbol, event_id = record["symbol"], record["id"]
        if not isinstance(symbol, str) or not isinstance(event_id, str) or not event_id:
            raise ValueError
        if not isfinite(ratio) or ratio <= 0:
            raise ValueError
        return Split(event_id, symbol, date.fromisoformat(record["ex_date"]),
                     date.fromisoformat(record["process_date"]), ratio)
    except (KeyError, TypeError, ValueError, ArithmeticError):
        raise MarketDataError("Alpaca returned an invalid split record.") from None
