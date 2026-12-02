from datetime import date, datetime, timezone

import pytest
from requests import Timeout

from quantsight.provider import AlpacaProvider, MarketDataError


class Reply:
    def __init__(self, status_code=200, body=None, headers=None):
        self.status_code = status_code
        self.body = body
        self.headers = headers or {}

    def json(self):
        return self.body


class HTTP:
    def __init__(self, *replies):
        self.replies = iter(replies)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return reply


def bar(day, close=100):
    return {"t": f"{day}T05:00:00Z", "o": close, "h": close + 1,
            "l": close - 1, "c": close, "v": 1200, "n": 120, "vw": close}


def test_fetch_batches_symbols_and_reads_all_pages_and_splits():
    split = {"id": "split-1", "symbol": "AAPL", "ex_date": "2026-11-25",
             "process_date": "2026-11-24", "old_rate": 1, "new_rate": 2}
    http = HTTP(
        Reply(body={"bars": {"AAPL": [bar("2026-11-25")]}, "next_page_token": "more"}),
        Reply(body={"bars": {"SPY": [bar("2026-11-25", 500)]}, "next_page_token": None}),
        Reply(body={"corporate_actions": {"forward_splits": [split]}, "next_page_token": "actions"}),
        Reply(body={"corporate_actions": {}, "next_page_token": None}),
    )
    adapter = AlpacaProvider("test-key", "test-secret", session=http)
    result = adapter.fetch(("AAPL", "SPY"), date(2026, 11, 25), date(2026, 11, 27),
                           now=datetime(2026, 11, 27, 19, tzinfo=timezone.utc))
    assert [(item.symbol, item.session, item.close) for item in result.bars] == [
        ("AAPL", date(2026, 11, 25), 100.0), ("SPY", date(2026, 11, 25), 500.0),
    ]
    assert result.splits[0].ratio == 2
    assert result.splits[0].processed_on == date(2026, 11, 24)
    assert result.source == "Alpaca" and result.feed == "sip"
    query = http.calls[0][1]["params"]
    assert query["symbols"] == "AAPL,SPY" and query["feed"] == "sip"
    assert query["timeframe"] == "1Day" and query["adjustment"] == "raw"
    assert query["end"] == "2026-11-25T00:00:00-05:00"
    assert http.calls[1][1]["params"]["page_token"] == "more"
    assert http.calls[3][1]["params"]["page_token"] == "actions"
    assert http.calls[0][1]["allow_redirects"] is False


def test_pagination_failure_discards_partial_result_and_hides_response_body():
    http = HTTP(Reply(body={"bars": {"AAPL": [bar("2026-11-25")]},
                            "next_page_token": "more"}),
                Reply(403, {"message": "test-secret"}))
    with pytest.raises(MarketDataError, match="403") as failure:
        fetch_day(AlpacaProvider("test-key", "test-secret", session=http))
    assert "test-secret" not in str(failure.value)
    assert len(http.calls) == 2


def test_throttling_and_timeouts_retry_with_a_bound(monkeypatch):
    sleeps = []
    monkeypatch.setattr("quantsight.provider.sleep", sleeps.append)
    http = HTTP(Reply(429, headers={"Retry-After": "2"}), Timeout(),
                Reply(body={"bars": {}, "next_page_token": None}),
                Reply(body={"corporate_actions": {}, "next_page_token": None}))
    assert fetch_day(AlpacaProvider("test-key", "test-secret", session=http)).bars == ()
    assert sleeps == [2, 2]
    assert len(http.calls) == 4
    restricted = HTTP(Reply(429, headers={"Retry-After": "120"}))
    with pytest.raises(MarketDataError, match="rate limit"):
        fetch_day(AlpacaProvider("test-key", "test-secret", session=restricted))
    assert len(restricted.calls) == 1


def test_alpaca_rate_limit_reset_prevents_an_early_retry(monkeypatch):
    monkeypatch.setattr("quantsight.provider.epoch_time", lambda: 1_000.0, raising=False)
    sleeps = []
    monkeypatch.setattr("quantsight.provider.sleep", sleeps.append)
    http = HTTP(Reply(429, headers={"X-RateLimit-Reset": "1060"}),
                Reply(body={"bars": {}, "next_page_token": None}),
                Reply(body={"corporate_actions": {}, "next_page_token": None}))
    with pytest.raises(MarketDataError, match="rate limit"):
        fetch_day(AlpacaProvider("test-key", "test-secret", session=http))
    assert sleeps == [] and len(http.calls) == 1


@pytest.mark.parametrize("symbol, end, error", [
    ("AAPL", date(2026, 11, 25), "credentials"),
    ("INVALID", date(2026, 11, 25), "Unsupported ticker"),
    ("AAPL", date(2026, 11, 24), "Start date"),
])
def test_invalid_input_and_missing_credentials_make_no_calls(monkeypatch, symbol, end, error):
    monkeypatch.delenv("APCA_API_KEY_ID", raising=False)
    monkeypatch.delenv("APCA_API_SECRET_KEY", raising=False)
    http = HTTP()
    with pytest.raises((ValueError, MarketDataError), match=error):
        AlpacaProvider(session=http).fetch((symbol,), date(2026, 11, 25), end,
                                          now=datetime(2026, 11, 27, tzinfo=timezone.utc))
    assert http.calls == []


def test_repeated_page_token_cannot_loop():
    repeated = Reply(body={"bars": {}, "next_page_token": "repeat"})
    http = HTTP(repeated, repeated)
    with pytest.raises(MarketDataError, match="pagination"):
        fetch_day(AlpacaProvider("test-key", "test-secret", session=http))
    assert len(http.calls) == 2


def test_malformed_bar_is_rejected():
    item = bar("2026-11-25") | {"h": 50}
    http = HTTP(Reply(body={"bars": {"AAPL": [item]}, "next_page_token": None}))
    with pytest.raises(MarketDataError, match="OHLCV"):
        fetch_day(AlpacaProvider("test-key", "test-secret", session=http))


def fetch_day(adapter):
    day = date(2026, 11, 25)
    return adapter.fetch(("AAPL", "SPY"), day, day,
                         now=datetime(2026, 11, 27, tzinfo=timezone.utc))
