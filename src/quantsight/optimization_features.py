"""Trailing features for the isolated pre-benchmark experiment."""

from math import sqrt

import pandas as pd

from quantsight.data import MarketSnapshot
from quantsight.features import (
    REGIME_FEATURES,
    STANDARD_FEATURES,
    _across_contiguous_bars,
    _stock_series,
    _volatility,
    build_features,
)
from quantsight.provider import MARKET_PROXY
from quantsight.sessions import completed_sessions


RELATIVE_VOLUME_FEATURES = (
    "relative_return_5", "relative_return_20", "volume_change_1d", "volume_trend_5_20",
)
MOMENTUM_TREND_FEATURES = (
    "return_10", "return_60", "volatility_adjusted_momentum_20", "stock_sma_50_slope_5",
    "market_sma_50_gap", "market_sma_50_slope_5",
)
INTERACTIONS = ("bearish_x_rsi", "high_volatility_x_momentum_20")
EXPANDED = STANDARD_FEATURES + RELATIVE_VOLUME_FEATURES + MOMENTUM_TREND_FEATURES
FEATURE_SETS = {
    "technical": STANDARD_FEATURES,
    "relative_volume": STANDARD_FEATURES + RELATIVE_VOLUME_FEATURES,
    "momentum_trend": STANDARD_FEATURES + MOMENTUM_TREND_FEATURES,
    "expanded": EXPANDED,
    "expanded_regime": EXPANDED + REGIME_FEATURES,
    "expanded_interactions": EXPANDED + REGIME_FEATURES + INTERACTIONS,
}


def _stock_inputs(bars: pd.DataFrame) -> pd.DataFrame:
    close, volume = bars.close, bars.volume
    volatility = _volatility(close) * sqrt(20 / 252)
    returns = close.pct_change(20, fill_method=None)
    adjusted = returns.div(volatility.where(volatility > 0)).mask(volatility.eq(0), 0.0)
    prior_volume = volume.shift(1)
    average_volume = volume.rolling(20).mean()
    return pd.DataFrame({
        "stock_return_5": close.pct_change(5, fill_method=None),
        "stock_return_20": returns,
        "volume_change_1d": volume.div(prior_volume.where(prior_volume > 0)).sub(1),
        "volume_trend_5_20": volume.rolling(5).mean().div(average_volume.where(average_volume > 0)).sub(1),
        "return_10": close.pct_change(10, fill_method=None),
        "return_60": close.pct_change(60, fill_method=None),
        "volatility_adjusted_momentum_20": adjusted,
        "stock_sma_50_slope_5": close.rolling(50).mean().pct_change(5, fill_method=None),
    })


def _market_inputs(bars: pd.DataFrame) -> pd.DataFrame:
    close = bars.close
    sma = close.rolling(50).mean()
    return pd.DataFrame({
        "market_return_5": close.pct_change(5, fill_method=None),
        "market_return_20": close.pct_change(20, fill_method=None),
        "market_sma_50_gap": close.div(sma).sub(1),
        "market_sma_50_slope_5": sma.pct_change(5, fill_method=None),
    })


def extra_features(stock: pd.DataFrame, proxy: pd.DataFrame) -> pd.DataFrame:
    """Align date-matched trailing inputs without carrying data across a gap."""
    features = _across_contiguous_bars(stock, _stock_inputs).join(
        _across_contiguous_bars(proxy, _market_inputs)
    )
    for window in (5, 20):
        features[f"relative_return_{window}"] = features[f"stock_return_{window}"] - features[f"market_return_{window}"]
    return features.loc[:, list(RELATIVE_VOLUME_FEATURES + MOMENTUM_TREND_FEATURES)]


def build_optimization_features(snapshot: MarketSnapshot, schedule: pd.DataFrame) -> pd.DataFrame:
    base = build_features(snapshot, schedule)
    index = completed_sessions(schedule.loc[snapshot.start:snapshot.end], snapshot.as_of).index
    stock = _stock_series(snapshot.rows, snapshot.ticker, index)
    market = _stock_series(snapshot.rows, MARKET_PROXY, index)
    result = base.join(extra_features(stock, market))
    result["bearish_x_rsi"] = result.regime_bearish.astype(float) * (result.rsi_14 - 50) / 50
    result["high_volatility_x_momentum_20"] = result.high_volatility.astype(float) * result.momentum_20
    result["features_ready"] = result.loc[:, list(FEATURE_SETS["expanded_interactions"])].notna().all(axis=1)
    return result
