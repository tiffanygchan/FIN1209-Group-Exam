from datetime import date, datetime, timezone
from math import log, sqrt

import pandas as pd
import pytest

from quantsight.data import MarketSnapshot
from quantsight.features import REGIME_FEATURES, STANDARD_FEATURES, build_features
from quantsight.provider import Bar, MarketRows, Split
from quantsight.sessions import sessions


AS_OF = datetime(2025, 12, 2, 12, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def schedule():
    return sessions(date(2024, 1, 2), date(2025, 12, 2))


def snapshot(schedule, prices, market=None, volumes=None, splits=(), as_of=AS_OF):
    days = schedule.index[:len(prices)]
    if market is None:
        market = [500.0] * len(prices)
    if volumes is None:
        volumes = [1000] * len(prices)
    stock_bars = [Bar("AAPL", day, price, price + 1, price - 1, price, volume)
                  for day, price, volume in zip(days, prices, volumes) if price is not None]
    proxy_bars = [Bar("SPY", day, price, price + 1, price - 1, price, 2000)
                  for day, price in zip(days, market) if price is not None]
    return MarketSnapshot(
        ticker="AAPL", start=days[0], end=days[-1], as_of=as_of,
        rows=MarketRows(tuple(stock_bars + proxy_bars), splits), snapshot_id="test-fixture",
        fetched_at=as_of, latest_available_dates={}, missing_sessions={},
    )


def test_indicator_values_follow_hand_calculated_last_session_shock(schedule):
    stock = snapshot(schedule, [100] * 59 + [110], volumes=[1000] * 59 + [2000])
    frame = build_features(stock, schedule)
    row = frame.iloc[-1]
    macd = 10 * (2 / 13 - 2 / 27)
    assert row.rsi_14 == 100 and frame.iloc[-2].rsi_14 == 50
    assert row.macd == pytest.approx(macd / 110)
    assert row.macd_signal == pytest.approx(0.2 * macd / 110)
    assert row.macd_histogram == pytest.approx(0.8 * macd / 110)
    assert row.sma_20 == pytest.approx(100.5)
    assert row.sma_50 == pytest.approx(100.2)
    assert row.ema_20 == pytest.approx(100 + 20 / 21)
    assert row.ema_50 == pytest.approx(100 + 20 / 51)
    assert row.sma_20_gap == pytest.approx(110 / 100.5 - 1)
    assert row.ema_50_gap == pytest.approx(110 / (100 + 20 / 51) - 1)
    assert tuple(row[["return_1d", "momentum_5", "momentum_20"]]) == pytest.approx((0.1, 0.1, 0.1))
    assert row.relative_volume == pytest.approx(2000 / 1050 - 1)
    assert row.volatility_20 == pytest.approx(log(1.1) * sqrt(252 / 20))
    assert frame.iloc[-2].volatility_20 == 0
    assert bool(row.technical_ready) and not bool(row.features_ready)


def test_wilder_rsi_uses_its_initial_mean_and_then_smooths(schedule):
    stock = snapshot(schedule, [100] + [101, 100] * 7 + [102])
    result = build_features(stock, schedule).rsi_14
    assert result.iloc[:14].isna().all()
    assert result.iloc[14] == pytest.approx(50)
    assert result.iloc[15] == pytest.approx(100 * 8.5 / 15)


@pytest.mark.parametrize("market, trend, high", [
    ([300 + i for i in range(300)], "Bullish", False),
    ([800 - i for i in range(300)], "Bearish", True),
    ([500] * 300, "Sideways", False),
    ([500] * 299 + [525], "Bullish", True),
    ([500] * 299 + [503], "Sideways", True),
])
def test_market_regime_has_a_separate_volatility_flag(schedule, market, trend, high):
    stock = snapshot(schedule, [100] * len(market), market)
    frame = build_features(stock, schedule)
    assert frame.high_volatility.iloc[:272].isna().all()
    row = frame.iloc[-1]
    assert row.trend == trend
    assert bool(row.high_volatility) is high
    assert bool(row.features_ready)
    assert bool(row[f"regime_{trend.lower()}"])
    assert sum(bool(row[name]) for name in REGIME_FEATURES if name != "high_volatility") == 1


def test_split_normalizes_returns_and_volume_without_turning_a_tie_into_up(schedule):
    days = schedule.index
    split = Split("split", "AAPL", days[59], days[58], 2)
    stock = snapshot(schedule, [100] * 59 + [51, 51], volumes=[1000] * 59 + [2000, 2000],
                     splits=(split,))
    result = build_features(stock, schedule)
    assert result.loc[days[58], "target_date"] == days[59]
    assert bool(result.loc[days[58], "actual_up"])
    assert result.loc[days[58], "actual_return"] == pytest.approx(0.02)
    assert result.loc[days[59], "return_1d"] == pytest.approx(0.02)
    assert result.loc[days[59], "relative_volume"] == 0
    assert result.loc[days[59], "raw_close"] == 51
    assert not bool(result.loc[days[59], "actual_up"])


def test_gap_resets_windows_and_does_not_turn_later_close_into_target(schedule):
    days = schedule.index
    prices = [100] * 58 + [None] + [101] * 55
    result = build_features(snapshot(schedule, prices), schedule)
    assert result.loc[days[57], "target_date"] == days[58]
    assert pd.isna(result.loc[days[57], "actual_up"])
    assert days[58] not in result.index
    assert pd.isna(result.loc[days[59], "return_1d"])
    assert not bool(result.loc[days[107], "technical_ready"])
    assert bool(result.loc[days[108], "technical_ready"])


def test_late_split_leaves_unknown_period_and_its_target_ungraded(schedule):
    days = schedule.index
    split = Split("late", "AAPL", days[60], days[62], 2)
    result = build_features(snapshot(schedule, [100] * 60 + [51] * 6, splits=(split,)), schedule)
    assert pd.isna(result.loc[days[59], "actual_up"])
    assert not bool(result.loc[days[60], "technical_ready"])
    assert pd.isna(result.loc[days[61], "actual_up"])
    assert pd.isna(result.loc[days[62], "return_1d"])
    assert result.loc[days[62], "split_neutral_close"] == 102


def test_future_prices_volume_and_splits_do_not_change_prior_features(schedule):
    pivot = 300
    split = Split("future", "AAPL", schedule.index[pivot], schedule.index[pivot - 7], 2)
    proxy_split = Split("proxy-future", "SPY", schedule.index[pivot + 1], schedule.index[pivot], 3)
    original = snapshot(schedule, [100 + i for i in range(310)], [500 + i for i in range(310)])
    changed = snapshot(schedule, [100 + i for i in range(pivot)] + [50] * 10,
                       [500 + i for i in range(pivot)] + [200] * 10,
                       [1000] * pivot + [10_000] * 10, (split, proxy_split))
    left, right = [build_features(stock, schedule) for stock in (original, changed)]
    columns = list(STANDARD_FEATURES + REGIME_FEATURES) + ["trend", "features_ready"]
    pd.testing.assert_frame_equal(left.iloc[:pivot][columns], right.iloc[:pivot][columns])
    pd.testing.assert_series_equal(left.actual_up.iloc[:pivot - 1], right.actual_up.iloc[:pivot - 1])
    assert not {"target_date", "actual_up", "actual_return"} & set(columns)


def test_incomplete_bar_never_becomes_feature_or_actual_outcome(schedule):
    days = schedule.index
    as_of = schedule.loc[days[70], "available_at"].to_pydatetime()
    stock = snapshot(schedule, [100] * 71 + [1000], as_of=as_of)
    frame = build_features(stock, schedule)
    assert frame.index[-1] == days[70]
    assert frame.iloc[-1].target_date == days[71]
    assert pd.isna(frame.iloc[-1].actual_up)
    assert frame.iloc[-1].raw_close == 100
