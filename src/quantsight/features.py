"""Causal stock indicators, SPY regimes, and adjacent-session outcomes."""

from collections.abc import Callable
from math import log, sqrt

import pandas as pd

from quantsight.data import MarketSnapshot
from quantsight.provider import MARKET_PROXY, MarketRows
from quantsight.sessions import completed_sessions


STANDARD_FEATURES = (
    "rsi_14", "macd", "macd_signal", "macd_histogram",
    "sma_20_gap", "sma_50_gap", "ema_20_gap", "ema_50_gap",
    "return_1d", "momentum_5", "momentum_20", "relative_volume", "volatility_20",
)
REGIME_FEATURES = (
    "regime_bullish", "regime_bearish", "regime_sideways", "high_volatility",
)
RETURN_ROUNDING_TOLERANCE = 1e-12


def build_features(snapshot: MarketSnapshot, schedule: pd.DataFrame) -> pd.DataFrame:
    """Build features at each completed origin. Include the next session in the schedule.

    Warm-up and unavailable labels stay missing. Model callers use the explicit
    feature column tuples and `features_ready` for paired comparisons.
    """
    proposed = schedule.loc[snapshot.start:snapshot.end]
    index = completed_sessions(proposed, snapshot.as_of).index
    stock = _stock_series(snapshot.rows, snapshot.ticker, index)
    proxy = _stock_series(snapshot.rows, MARKET_PROXY, index)
    indicators = _across_contiguous_bars(stock, _indicators)
    regimes = _across_contiguous_bars(proxy, _regimes)
    result = indicators.join(regimes)
    result["raw_close"] = stock["raw_close"]
    result["raw_volume"] = stock["raw_volume"]
    result["split_neutral_close"] = stock["close"]

    exchange_dates = pd.Series(schedule.index, index=schedule.index, dtype=object)
    result["target_date"] = exchange_dates.shift(-1).reindex(index)
    result["target_available_at"] = schedule["available_at"].shift(-1).reindex(index)
    result["target_raw_close"] = stock["raw_close"].shift(-1)
    outcome = stock["close"].shift(-1).div(stock["close"]).sub(1)
    # A split factor can produce a tiny rounding residue on an unchanged close.
    outcome = outcome.mask(outcome.abs() <= RETURN_ROUNDING_TOLERANCE, 0)
    result["actual_return"] = outcome
    result["actual_up"] = outcome.gt(0).astype("boolean").where(outcome.notna())

    result["technical_ready"] = result.loc[:, list(STANDARD_FEATURES)].notna().all(axis=1)
    result["regime_ready"] = result.loc[:, list(REGIME_FEATURES)].notna().all(axis=1)
    result["features_ready"] = result["technical_ready"] & result["regime_ready"]
    return result.loc[result["raw_close"].notna()]


def _stock_series(rows: MarketRows, symbol: str, index: pd.Index) -> pd.DataFrame:
    records = [(bar.session, bar.close, bar.volume) for bar in rows.bars if bar.symbol == symbol]
    stock = pd.DataFrame(records, columns=["session", "raw_close", "raw_volume"])
    stock = stock.set_index("session").astype(float).reindex(index)
    factors = pd.Series(1.0, index=index)
    known = pd.Series(True, index=index)

    if len(index):
        for split in rows.splits:
            if split.symbol != symbol or not index[0] <= split.session <= index[-1]:
                continue
            # Adjust forward, so a split can never rescale a prior input.
            start = index.searchsorted(split.session)
            factors.iloc[start] *= split.ratio
            if split.processed_on > index[start]:
                known.iloc[start:index.searchsorted(split.processed_on)] = False

    cumulative = factors.cumprod()
    stock["close"] = stock["raw_close"].mul(cumulative).where(known)
    stock["volume"] = stock["raw_volume"].div(cumulative).where(known)
    return stock


def _across_contiguous_bars(stock: pd.DataFrame,
                            calculate: Callable[[pd.DataFrame], pd.DataFrame]) -> pd.DataFrame:
    valid = stock["close"].notna()
    # A missing bar starts a new segment so no trailing window spans the gap.
    segments = stock.loc[valid].groupby((~valid).cumsum(), sort=False)
    frames = [calculate(segment) for _, segment in segments]
    metrics = pd.concat(frames) if frames else calculate(stock.iloc[:0])
    return metrics.reindex(stock.index)


def _indicators(stock: pd.DataFrame) -> pd.DataFrame:
    price, volume = stock["close"], stock["volume"]
    values = pd.DataFrame(index=stock.index)
    values["rsi_14"] = _rsi(price)

    macd = _ema(price, 12) - _ema(price, 26)
    signal = _ema(macd, 9)
    values["macd"] = macd.div(price)
    values["macd_signal"] = signal.div(price)
    values["macd_histogram"] = (macd - signal).div(price)

    for period in (20, 50):
        for name, average in (("sma", price.rolling(period).mean()), ("ema", _ema(price, period))):
            column = f"{name}_{period}"
            values[column] = average
            values[f"{column}_gap"] = price.div(average).sub(1)

    values["return_1d"] = price.pct_change(fill_method=None)
    values["momentum_5"] = price.pct_change(5, fill_method=None)
    values["momentum_20"] = price.pct_change(20, fill_method=None)
    average_volume = volume.rolling(20).mean()
    values["relative_volume"] = volume.div(average_volume.where(average_volume > 0)).sub(1)
    values["volatility_20"] = _volatility(price)
    return values


def _regimes(stock: pd.DataFrame) -> pd.DataFrame:
    price = stock["close"]
    moving_average = price.rolling(50).mean()
    spread = price.div(moving_average).sub(1)
    slope = moving_average.pct_change(5, fill_method=None)
    valid = slope.notna()
    trend = pd.Series("Sideways", index=price.index, dtype="string").where(valid)
    trend.loc[(spread > 0.01) & (slope > 0)] = "Bullish"
    trend.loc[(spread < -0.01) & (slope < 0)] = "Bearish"

    volatility = _volatility(price)
    threshold = volatility.shift(1).rolling(252).quantile(0.8)
    high_volatility = volatility.gt(threshold).astype("boolean").where(threshold.notna())
    return pd.DataFrame({
        "trend": trend,
        "regime_bullish": trend.eq("Bullish"),
        "regime_bearish": trend.eq("Bearish"),
        "regime_sideways": trend.eq("Sideways"),
        "market_volatility_20": volatility,
        "market_volatility_threshold": threshold,
        "high_volatility": high_volatility,
    }, index=price.index)


def _ema(values: pd.Series, period: int) -> pd.Series:
    return values.ewm(span=period, adjust=False, min_periods=period).mean()


def _rsi(price: pd.Series) -> pd.Series:
    period = 14
    changes = price.diff()
    gains = _wilder_average(changes.clip(lower=0), period)
    losses = _wilder_average(-changes.clip(upper=0), period)
    return (100 - 100 / (1 + gains.div(losses))).mask(gains.eq(0) & losses.eq(0), 50)


def _wilder_average(values: pd.Series, period: int) -> pd.Series:
    if len(values) <= period:
        return pd.Series(float("nan"), index=values.index)
    # The first complete average is the mean of the first 14 price changes.
    seeded = values.iloc[period:].copy()
    seeded.iloc[0] = values.iloc[1:period + 1].mean()
    return seeded.ewm(alpha=1 / period, adjust=False).mean().reindex(values.index)


def _volatility(price: pd.Series) -> pd.Series:
    return price.map(log).diff().rolling(20).std().mul(sqrt(252))
