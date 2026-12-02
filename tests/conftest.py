from datetime import date

import pandas as pd
import pytest

from quantsight.features import REGIME_FEATURES, STANDARD_FEATURES
from quantsight.sessions import sessions


@pytest.fixture(scope="session")
def model_frame():
    schedule = sessions(date(2016, 1, 4), date(2026, 12, 2))
    dates = schedule.index[:-1]
    row = pd.Series(range(len(dates)), index=dates)
    signal = (row % 11 - 5) / 10
    actual = ((signal + (row % 3 - 1) / 5) > 0).astype("boolean")
    actual.iloc[-1] = pd.NA
    trend = row.map(lambda i: ("Bullish", "Sideways", "Bearish")[i % 3])
    frame = pd.DataFrame(0.0, index=dates, columns=STANDARD_FEATURES + REGIME_FEATURES)
    frame["rsi_14"] = 55 + signal * 10
    frame["macd_histogram"] = signal / 10
    frame["return_1d"] = signal / 100
    frame["sma_20_gap"] = signal / 10
    frame["momentum_5"] = (row % 7 - 3) / 100
    frame["trend"] = trend
    for regime in ("Bullish", "Bearish", "Sideways"):
        frame[f"regime_{regime.lower()}"] = trend.eq(regime)
    frame["high_volatility"] = row.mod(5).eq(0)
    frame["features_ready"] = True
    frame["target_date"] = schedule.index[1:]
    frame["target_available_at"] = schedule.available_at.iloc[1:].to_numpy()
    frame["actual_up"] = actual
    frame["raw_close"] = 100.0
    frame["target_raw_close"] = actual.map({True: 101.0, False: 99.0})
    frame["actual_return"] = actual.map({True: 0.01, False: -0.01})
    return frame
