"""Read-only market data and model adapters for the Streamlit dashboard."""

from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import pickle
import os
import sqlite3

import pandas as pd

from quantsight.backtest import DEMO_END, DEMO_START
from quantsight.cohort import fit_fixed_models
from quantsight.data import MarketSnapshot, NoMarketDataError, _snapshot
from quantsight.models import FeatureEffect, _training_rows
from quantsight.optimization import OPTIMIZATION_CUTOFF, cached_research_frame, score_frozen
from quantsight.optimization_features import build_optimization_features
from quantsight.provider import HISTORY_START, MARKET_PROXY, STOCK_NAMES
from quantsight.sessions import NEW_YORK, completed_sessions, sessions


TICKERS = tuple(STOCK_NAMES)
MODEL_LABELS = {
    "champion": "Logistic Regression · Fixed settings",
    "forest_standard": "Random Forest · Phase 3",
    "forest_regime": "Random Forest · Regime aware",
    "logistic_standard": "Logistic Regression · Phase 3",
    "logistic_regime": "Logistic Regression · Regime aware",
    "always_up": "Always Up",
    "persistence": "Direction persistence",
    "training_majority": "Training majority",
    "technical_rule": "Traditional technical rule",
    "phase3_forest": "Random Forest · Phase 3 recipe",
    "phase3_raw": "Random Forest · Raw probabilities",
    "decision_only": "Random Forest · Tuned decision",
    "logistic": "Optimized Logistic Regression",
    "forest": "Tuned Random Forest",
    "boosting": "Shallow gradient boosting",
    "ensemble": "Equal-weight ensemble",
}
FEATURE_LABELS = {
    "relative_return_5": "5-session strength vs. SPY",
    "relative_return_20": "20-session strength vs. SPY",
    "volume_change_1d": "One-day volume change",
    "volume_trend_5_20": "5-to-20-session volume ratio",
    "relative_volume": "Relative volume",
    "rsi_14": "14-session RSI",
    "volatility_20": "20-session volatility",
    "macd": "MACD",
    "macd_signal": "MACD signal",
    "macd_histogram": "MACD histogram",
    "sma_20_gap": "Distance from 20-session SMA",
    "sma_50_gap": "Distance from 50-session SMA",
    "ema_20_gap": "Distance from 20-session EMA",
    "ema_50_gap": "Distance from 50-session EMA",
    "return_1d": "One-session return",
    "momentum_5": "5-session momentum",
    "momentum_20": "20-session momentum",
}


class DashboardUnavailable(ValueError):
    """The current view has insufficient local data or evaluation artifacts."""


@dataclass(frozen=True)
class Market:
    snapshot: MarketSnapshot
    features: pd.DataFrame


@dataclass(frozen=True)
class Estimate:
    origin: date
    target: date
    opens_at: datetime
    label: str
    probability_up: float
    threshold: float
    predicted_up: bool
    low_confidence: bool
    influences: tuple[FeatureEffect, ...]
    influence_note: str | None


def read_market(path: Path, ticker: str) -> Market:
    if not path.is_file():
        raise DashboardUnavailable("No local Alpaca cache was found. Use the project’s setup_alpaca.sh to populate it.")
    uri = path.resolve().as_uri() + "?mode=ro"
    if os.environ.get("QUANTSIGHT_IMMUTABLE_CACHE") == "1":
        uri += "&immutable=1"
    symbols = (ticker, MARKET_PROXY)
    try:
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            connection.execute("BEGIN")
            records = dict(connection.execute(
                "SELECT symbol, max(fetched_at) FROM bars WHERE symbol IN (?, ?) GROUP BY symbol", symbols,
            ))
            if ticker not in records or MARKET_PROXY not in records:
                raise DashboardUnavailable(f"Cached history for {ticker} and its SPY market proxy is unavailable.")
            observed = max(datetime.fromisoformat(value) for value in records.values())
            end = observed.astimezone(NEW_YORK).date()
            schedule = sessions(HISTORY_START, end + timedelta(days=14))
            eligible = completed_sessions(schedule.loc[:end], observed)
            if eligible.empty:
                raise DashboardUnavailable("The Alpaca cache has no published trading sessions.")
            snapshot = _snapshot(connection, ticker, symbols, tuple(eligible.index),
                                 HISTORY_START, end, observed, None)
    except (sqlite3.Error, NoMarketDataError):
        raise DashboardUnavailable("The local Alpaca cache could not be read. Refresh it using setup_alpaca.sh.") from None
    return Market(snapshot, build_optimization_features(snapshot, schedule))


def version(path: Path) -> tuple[int, int] | None:
    """Cache keys change when the local market or evaluation files are refreshed."""
    try:
        stats = path.stat()
    except FileNotFoundError:
        return None
    return stats.st_mtime_ns, stats.st_size


def read_frozen(directory: Path, ticker: str) -> tuple[dict, dict]:
    try:
        manifest = json.loads((directory / "manifest.json").read_text())
        payload = (directory / "frozen-models.pkl").read_bytes()
        if manifest["ticker"] != ticker or sha256(payload).hexdigest() != manifest["frozen_artifact_sha256"]:
            raise DashboardUnavailable("The saved model artifact or ticker does not match its local manifest.")
        # This directory holds the project's locally generated optimization output.
        return manifest, pickle.loads(payload)
    except (OSError, KeyError, ValueError, pickle.UnpicklingError, ImportError, EOFError) as error:
        if isinstance(error, DashboardUnavailable):
            raise
        raise DashboardUnavailable("The locally generated optimized model is unavailable or unreadable.") from None


def models_for_ticker(directory: Path, cache_path: Path, ticker: str) -> tuple[dict, dict]:
    manifest, frozen = read_frozen(directory, "AAPL")
    if ticker == "AAPL":
        return manifest, frozen
    try:
        snapshot, features = cached_research_frame(cache_path, ticker)
        fitted = fit_fixed_models(features, manifest)
    except (OSError, ValueError, sqlite3.Error, KeyError) as error:
        raise DashboardUnavailable(f"{ticker} fixed-settings model is unavailable. {error}") from None
    return {"ticker": ticker, "snapshot_id": snapshot.snapshot_id, "winner": manifest["winner"]}, fitted


def estimate(market: Market, directory: Path, cache_path: Path, models: tuple[dict, dict] | None = None) -> Estimate:
    latest = market.features.iloc[-1]
    if not latest.features_ready or pd.isna(latest.target_date):
        raise DashboardUnavailable("The latest stock and SPY inputs are incomplete or still warming up.")
    manifest, frozen = models if models is not None else models_for_ticker(directory, cache_path, market.snapshot.ticker)
    forecast = score_frozen(frozen, market.features.iloc[[-1]]).loc[lambda rows: rows.model.eq("champion")].iloc[0]
    target = latest.target_date
    opens_at = sessions(target, target).loc[target, "opens_at"]
    influences, influence_note = _influences(latest, frozen, manifest, cache_path, market.snapshot.ticker)
    probability, threshold = float(forecast.probability_up), float(forecast.threshold)
    return Estimate(
        origin=latest.name, target=target, opens_at=opens_at,
        label=MODEL_LABELS.get(manifest["winner"], manifest["winner"]),
        probability_up=probability, threshold=threshold, predicted_up=bool(forecast.predicted_up),
        low_confidence=abs(probability - threshold) < .05, influences=influences, influence_note=influence_note,
    )


def _influences(latest: pd.Series, frozen: dict, manifest: dict, path: Path,
                ticker: str) -> tuple[tuple[FeatureEffect, ...], str | None]:
    try:
        snapshot, reference = cached_research_frame(path, ticker)
    except (OSError, ValueError, sqlite3.Error):
        return (), "The exact training reference is unavailable for explaining this estimate."
    if snapshot.snapshot_id != manifest.get("snapshot_id"):
        return (), "The training reference fingerprint has changed. The saved model still supplies the direction."

    columns = list(dict.fromkeys(column for model in frozen["champion"] for column in model["columns"]))
    neutral = _training_rows(reference, OPTIMIZATION_CUTOFF).loc[:, columns].astype(float).median()
    probes = pd.DataFrame([latest] * (len(columns) + 1)).reset_index(drop=True)
    for number, column in enumerate(columns, 1):
        probes.loc[number, column] = neutral[column]
    predictions = score_frozen(frozen, probes)
    probability = predictions.loc[predictions.model.eq("champion"), "probability_up"].to_list()
    effects = [FeatureEffect(column, float(latest[column]), float(neutral[column]), probability[0] - updated)
               for column, updated in zip(columns, probability[1:], strict=True)]
    return tuple(sorted(effects, key=lambda value: abs(value.effect_on_probability), reverse=True)[:3]), None


def read_replay_csv(path: Path) -> pd.DataFrame:
    flags = {column: "boolean" for column in ("actual_up", "predicted_up", "correct", "low_confidence")}
    rows = pd.read_csv(path, dtype=flags)
    for column in ("origin_date", "target_date"):
        rows[column] = pd.to_datetime(rows[column], errors="raise").dt.date
    return rows


def saved_demo(directory: Path, snapshot: MarketSnapshot, start: date, end: date) -> pd.DataFrame | None:
    if start < DEMO_START or end > DEMO_END:
        return None
    try:
        provenance = json.loads((directory / "provenance.json").read_text())
        if provenance["ticker"] != snapshot.ticker or provenance["snapshot_id"] != snapshot.snapshot_id:
            return None
        rows = read_replay_csv(directory / "demo-predictions.csv")
        if not rows.ticker.eq(snapshot.ticker).all() or not rows.snapshot_id.eq(snapshot.snapshot_id).all():
            return None
        return rows.loc[rows.target_date.between(start, end)]
    except (OSError, ValueError, KeyError, AttributeError):
        return None


def published_through(now: datetime) -> date | None:
    today = now.astimezone(NEW_YORK).date()
    recent = completed_sessions(sessions(today - timedelta(days=14), today), now)
    return None if recent.empty else recent.index[-1]


def latest_completed_session(now: datetime) -> date | None:
    today = now.astimezone(NEW_YORK).date()
    recent = sessions(today - timedelta(days=14), today)
    closed = recent.loc[recent.closes_at.le(now)]
    return None if closed.empty else closed.index[-1]
