"""Walk-forward replay, frozen benchmarks, and immutable live forecasts."""

from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import date, datetime
import json
from pathlib import Path
import sqlite3

import pandas as pd

from quantsight.models import (
    FeatureEffect,
    FittedModels,
    InsufficientHistory,
    ModelSelection,
    fit_models,
    select_models,
    validation_folds,
)
from quantsight.provider import normalize_ticker
from quantsight.sessions import NEW_YORK, completed_sessions, sessions, utc_time


BENCHMARK_START = date(2025, 11, 3)
BENCHMARK_END = date(2026, 10, 30)
BENCHMARK_ORIGIN = date(2025, 10, 31)
DEMO_START = date(2026, 11, 2)
DEMO_END = date(2026, 12, 2)
MODEL_POLICY = "quantsight-phase3-v1"
OBSERVATION_COLUMNS = (
    "target_date", "target_available_at", "raw_close", "target_raw_close", "actual_return",
    "actual_up", "trend", "high_volatility",
)
RESULT_COLUMNS = (
    "ticker", "origin_date", *OBSERVATION_COLUMNS, "model", "selected", "selected_baseline",
    "predicted_up", "probability_up", "low_confidence", "correct", "fit_cutoff",
    "selection_cutoff", "snapshot_id", "policy",
)


class ForecastUnavailable(ValueError):
    """A forecast cannot be issued using the available sessions and history."""


@dataclass(frozen=True)
class ForecastRecord:
    ticker: str
    origin_date: date
    target_date: date
    issued_at: datetime
    model: str
    fit_cutoff: date
    selection_cutoff: date
    predicted_up: bool
    probability_up: float
    low_confidence: bool
    trend: str
    high_volatility: bool
    explanation: tuple[FeatureEffect, ...]
    snapshot_id: str
    policy: str


class BacktestEngine:
    """Reuse fitted models across date filters for one immutable data snapshot."""

    def __init__(self, frame: pd.DataFrame, *, ticker: str, snapshot_id: str):
        if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
            raise ValueError("Forecast origins must be unique and sorted chronologically.")
        self.ticker = normalize_ticker(ticker)
        self.snapshot_id = snapshot_id
        self._frame = frame.copy()
        self._ready = self._frame.loc[self._frame.features_ready]
        self._benchmark_selection: ModelSelection | None = None
        self._benchmark_fit: FittedModels | None = None
        self._months: dict[date, FittedModels] = {}
        self._origins_by_month: dict[date, list[date]] = {}
        for origin in self._ready.index:
            self._origins_by_month.setdefault(origin.replace(day=1), []).append(origin)

    @property
    def benchmark_selection(self) -> ModelSelection:
        if self._benchmark_selection is None:
            self._benchmark_selection = select_models(self._frame, cutoff=BENCHMARK_ORIGIN)
        return self._benchmark_selection

    def benchmark(self) -> pd.DataFrame:
        rows = _between_targets(self._ready, BENCHMARK_START, BENCHMARK_END)
        parts = []
        if not rows.empty:
            if self._benchmark_fit is None:
                self._benchmark_fit = fit_models(self._frame, self.benchmark_selection, cutoff=BENCHMARK_ORIGIN)
            parts.extend(self._predictions(rows, self._benchmark_fit))
        return _result(parts, BENCHMARK_START, BENCHMARK_END)

    def replay(self, start: date, end: date) -> pd.DataFrame:
        if start > end:
            raise ValueError("Start date must be on or before end date.")
        rows = _between_targets(self._ready, start, end)
        parts = []
        for _, month in rows.groupby(lambda origin: origin.replace(day=1), sort=True):
            try:
                fitted = self._monthly_fit(month.index[-1])
            except InsufficientHistory:
                continue
            month = month.loc[month.index >= fitted.cutoff]
            parts.extend(self._predictions(month, fitted))
        return _result(parts, start, end)

    def issue(self, *, now: datetime, database: Path) -> ForecastRecord:
        now = utc_time(now)
        today = now.astimezone(NEW_YORK).date()
        if self._frame.empty or self._frame.index[0] > today:
            raise ForecastUnavailable("No published forecast origin is available.")
        schedule = sessions(self._frame.index[0], min(today, self._frame.index[-1]))
        published = completed_sessions(schedule, now)
        origins = self._frame.index.intersection(published.index)
        if origins.empty:
            raise ForecastUnavailable("No published forecast origin is available.")
        origin = origins[-1]
        row = self._frame.loc[origin]
        target = row.target_date
        if pd.isna(target) or target <= origin:
            raise ForecastUnavailable("The next trading session is unavailable.")
        target_schedule = sessions(origin, target)
        if list(target_schedule.index) != [origin, target]:
            raise ForecastUnavailable("The forecast target is not the next exchange session.")

        database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(database)) as connection:
            _ensure_forecast_table(connection)
            existing = _read_forecast(connection, self.ticker, target)
            if existing is not None:
                return _visible_forecast(existing, now)
            if now >= target_schedule.loc[target, "opens_at"]:
                raise ForecastUnavailable("The target session has already opened.")
            if not row.features_ready:
                raise ForecastUnavailable("Indicator or regime history is insufficient for the latest origin.")

            try:
                fitted = self._monthly_fit(origin)
            except InsufficientHistory as error:
                raise ForecastUnavailable(str(error)) from None
            name = fitted.selection.headline
            chosen = fitted.predict(row)[name]
            record = ForecastRecord(
                ticker=self.ticker, origin_date=origin, target_date=target, issued_at=now, model=name,
                fit_cutoff=fitted.cutoff, selection_cutoff=fitted.selection.cutoff,
                predicted_up=chosen.predicted_up, probability_up=chosen.probability_up,
                low_confidence=chosen.low_confidence, trend=str(row.trend), high_volatility=bool(row.high_volatility),
                explanation=fitted.explain(row, name), snapshot_id=self.snapshot_id, policy=MODEL_POLICY,
            )
            with connection:
                connection.execute("""
                    INSERT INTO issued_forecasts (ticker, target_date, payload) VALUES (?, ?, ?)
                    ON CONFLICT(ticker, target_date) DO NOTHING
                    """, (self.ticker, target.isoformat(), json.dumps(asdict(record), default=str)))
                return _visible_forecast(_read_forecast(connection, self.ticker, target), now)

    def _monthly_fit(self, origin: date) -> FittedModels:
        month = origin.replace(day=1)
        cached = self._months.get(month)
        if cached is not None:
            if cached.cutoff <= origin:
                return cached
            raise InsufficientHistory("No model could be fitted by the requested origin.")

        for anchor in self._origins_by_month[month]:
            if anchor > origin:
                break
            try:
                validation_folds(self._frame, cutoff=anchor)
            except InsufficientHistory:
                continue
            selection = (self.benchmark_selection if anchor >= BENCHMARK_ORIGIN
                         else select_models(self._frame, cutoff=anchor))
            fitted = fit_models(self._frame, selection, cutoff=anchor)
            self._months[month] = fitted
            return fitted
        raise InsufficientHistory("No model could be fitted by the requested origin.")

    def _predictions(self, rows: pd.DataFrame, fitted: FittedModels) -> list[pd.DataFrame]:
        observations = rows.loc[:, list(OBSERVATION_COLUMNS)].assign(
            ticker=self.ticker, origin_date=rows.index, fit_cutoff=fitted.cutoff,
            selection_cutoff=fitted.selection.cutoff, snapshot_id=self.snapshot_id, policy=MODEL_POLICY,
        )
        output = []
        for name, predictions in fitted.predict_many(rows).items():
            result = observations.join(predictions).assign(
                model=name, selected=name == fitted.selection.headline,
                selected_baseline=name == fitted.selection.baseline,
            )
            result["correct"] = result.predicted_up.eq(result.actual_up).astype("boolean")
            result["low_confidence"] = result.low_confidence.astype("boolean")
            output.append(result)
        return output


def _between_targets(ready: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    known_targets = ready.loc[ready.target_date.notna()]
    return known_targets.loc[known_targets.target_date.between(start, end)]


def _result(parts: list[pd.DataFrame], start: date, end: date) -> pd.DataFrame:
    if parts:
        frame = pd.concat(parts, ignore_index=True).loc[:, list(RESULT_COLUMNS)]
        frame = frame.sort_values(["target_date", "model"], ignore_index=True)
    else:
        frame = pd.DataFrame(columns=RESULT_COLUMNS)
    frame.attrs.update(requested_start=start, requested_end=end)
    return frame


def _ensure_forecast_table(connection: sqlite3.Connection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS issued_forecasts (
            ticker TEXT NOT NULL, target_date TEXT NOT NULL, payload TEXT NOT NULL,
            PRIMARY KEY(ticker, target_date)
        )
        """)


def _read_forecast(connection: sqlite3.Connection, ticker: str, target: date) -> ForecastRecord | None:
    row = connection.execute("SELECT payload FROM issued_forecasts WHERE ticker=? AND target_date=?",
                             (ticker, target.isoformat())).fetchone()
    if row is None:
        return None
    values = json.loads(row[0])
    for field in ("origin_date", "target_date", "fit_cutoff", "selection_cutoff"):
        values[field] = date.fromisoformat(values[field])
    values["issued_at"] = datetime.fromisoformat(values["issued_at"])
    values["explanation"] = tuple(FeatureEffect(**effect) for effect in values["explanation"])
    return ForecastRecord(**values)


def _visible_forecast(record: ForecastRecord, now: datetime) -> ForecastRecord:
    if record.issued_at > now:
        raise ForecastUnavailable("The existing forecast was issued after the requested time.")
    return record


def run_replay(frame: pd.DataFrame, *, ticker: str, start: date, end: date, snapshot_id: str) -> pd.DataFrame:
    return BacktestEngine(frame, ticker=ticker, snapshot_id=snapshot_id).replay(start, end)


def run_benchmark(frame: pd.DataFrame, *, ticker: str, snapshot_id: str) -> pd.DataFrame:
    return BacktestEngine(frame, ticker=ticker, snapshot_id=snapshot_id).benchmark()


def issue_forecast(frame: pd.DataFrame, *, ticker: str, now: datetime, snapshot_id: str,
                   database: Path) -> ForecastRecord:
    return BacktestEngine(frame, ticker=ticker, snapshot_id=snapshot_id).issue(now=now, database=database)
