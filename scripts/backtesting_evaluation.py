"""Command-line runner for a frozen, existing-prediction profitability evaluation.

This runner only reads cached market data. It never trains models, refreshes data,
or manufactures prediction rows. See ``docs/backtesting-evaluation-runner.md``.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from math import isclose
from pathlib import Path
import platform
import sqlite3
import sys
from typing import Any

import pandas as pd

from quantsight.data import MarketSnapshot, _snapshot
from quantsight.features import build_features
from quantsight.profitability import (
    LIVE_SOURCE,
    REPLAY_SOURCE,
    ProfitabilityConfig,
    ProfitabilityResult,
    _normalize_predictions,
    _timing_eligibility,
    _bar_problem,
    run_profitability,
)
from quantsight.sessions import NEW_YORK, completed_sessions, sessions


KNOWN_SOURCES = (REPLAY_SOURCE, LIVE_SOURCE)
PROVISIONAL_KIND = "provisional_retrospective"
PROVISIONAL_LABEL = "PROVISIONAL - NOT OFFICIAL RESULTS"
REQUIRED_CACHE_COLUMNS = {
    "bars": {"symbol", "session", "open", "high", "low", "close", "volume", "fetched_at"},
    "coverage": {"symbol", "session", "checked_at"},
    "splits": {"id", "symbol", "session", "processed_on", "ratio"},
}
PREDICTION_REQUIRED = {
    "ticker", "origin_date", "target_date", "model", "predicted_up", "actual_up",
    "source_type", "issued_at", "fit_cutoff", "selection_cutoff", "snapshot_id",
    "model_version",
}
ACCURACY_REFERENCE_REQUIRED = {
    "ticker", "origin_date", "target_date", "model", "source_type",
    "predicted_up", "actual_up", "correct",
}


class EvaluationInputError(ValueError):
    """Raised when inputs cannot safely support the requested evaluation."""


@dataclass(frozen=True)
class ValidationReport:
    """Readiness checks and coverage counts; no financial results are calculated."""

    ready: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    model_ids: tuple[str, ...]
    source_types: tuple[str, ...]
    prediction_count: int
    ticker_counts: dict[str, int]
    timing_ineligible_count: int
    coverage_by_model_source: dict[tuple[str, str], dict[str, int | float]]
    cache_sha256: str | None = None
    snapshot_ids: dict[str, str] | None = None
    evaluation_sessions_by_source: dict[str, tuple[str, ...]] | None = None
    model_versions: dict[str, tuple[str, ...]] | None = None
    threshold_unavailable_count: int = 0
    outcome_checked_count: int = 0
    outcome_mismatch_count: int = 0
    outcome_mismatches: tuple[dict[str, Any], ...] = ()
    actual_outcome_status: str = "unverified"
    actual_accuracy_reference_status: str = "not_supplied"
    accuracy_reference_matched_count: int = 0
    accuracy_reference_mismatch_count: int = 0
    accuracy_reference_mismatches: tuple[dict[str, Any], ...] = ()
    data_snapshot_reference: str | None = None
    final_run_reference_at: str | None = None
    configured_model_thresholds: dict[str, dict[str, Any]] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-ready report with readable model/source coverage keys."""
        values = asdict(self)
        values["coverage_by_model_source"] = {
            f"{model}|{source}": counts
            for (model, source), counts in self.coverage_by_model_source.items()
        }
        return values


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_config(path: Path) -> dict[str, Any]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise EvaluationInputError("Configuration file is missing, unreadable, or invalid JSON.") from error
    if not isinstance(config, dict):
        raise EvaluationInputError("Configuration must be a JSON object.")
    required = {
        "evaluation_kind", "run_id", "run_label", "configuration_version",
        "starting_capital", "allocations", "transaction_cost_rate", "slippage_rate",
        "confidence_band", "primary_model", "comparison_model",
        "model_thresholds", "expected_periods_by_source", "snapshot_start", "snapshot_end",
        "snapshot_as_of", "data_cutoff_at", "approved_cache_sha256", "expected_snapshot_ids",
        "data_snapshot_reference",
    }
    missing = sorted(required - set(config))
    if missing:
        raise EvaluationInputError(f"Configuration is missing required values: {', '.join(missing)}")
    flat_versions = config.get("model_versions", {})
    ticker_versions = config.get("model_versions_by_ticker")
    if not isinstance(flat_versions, dict):
        raise EvaluationInputError("model_versions must be an object when supplied.")
    if ticker_versions is not None and not isinstance(ticker_versions, dict):
        raise EvaluationInputError("model_versions_by_ticker must be an object when supplied.")
    if not flat_versions and ticker_versions is None:
        raise EvaluationInputError("Configure model_versions or model_versions_by_ticker.")
    if config["evaluation_kind"] not in {"official", "synthetic_test", PROVISIONAL_KIND}:
        raise EvaluationInputError("Unsupported evaluation_kind.")
    if config["evaluation_kind"] == PROVISIONAL_KIND:
        if config.get("official_evaluation_authorized") is not False:
            raise EvaluationInputError("Provisional configuration must explicitly deny official authorization.")
        if not str(config["run_label"]).startswith(PROVISIONAL_LABEL):
            raise EvaluationInputError("Provisional run_label must start with PROVISIONAL - NOT OFFICIAL RESULTS.")
        if not all(isinstance(config.get(k), str) and config[k].strip()
                   for k in ("run_id", "configuration_version")):
            raise EvaluationInputError("Provisional run requires a distinct run ID and configuration version.")
        if not isinstance(config["expected_periods_by_source"], dict) or set(config["expected_periods_by_source"]) != {REPLAY_SOURCE}:
            raise EvaluationInputError("Provisional evaluation allows historical_reconstruction only.")
        limitations = config.get("provenance_limitations")
        if not isinstance(limitations, list) or not limitations or not all(
            isinstance(item, str) and item.strip() for item in limitations
        ):
            raise EvaluationInputError("Provisional evaluation requires explicit provenance limitations.")
        artifacts = config.get("model_artifacts_by_ticker", {})
        if not isinstance(artifacts, dict) or any(
            not isinstance(models, dict) or any(
                not isinstance(entry, dict) or entry.get("enable_aapl_legacy_metadata_exception", False) is not False
                for entry in models.values()
            ) for models in artifacts.values()
        ):
            raise EvaluationInputError("Provisional config cannot enable legacy artifact exceptions.")
    if not config["primary_model"] or not config["comparison_model"] or config["primary_model"] == config["comparison_model"]:
        raise EvaluationInputError("Configure distinct, exact primary and comparison model identifiers.")
    if config["evaluation_kind"] == "synthetic_test" and "synthetic" not in str(config["run_label"]).lower():
        raise EvaluationInputError("Synthetic configurations must clearly include 'SYNTHETIC' in run_label.")
    if not str(config["data_snapshot_reference"]).strip():
        raise EvaluationInputError("data_snapshot_reference must identify the frozen input snapshot.")
    if config["evaluation_kind"] in {"official", PROVISIONAL_KIND}:
        config["final_run_reference_at"] = config.get("final_run_reference_at")
        if not config["final_run_reference_at"]:
            raise EvaluationInputError("Official configuration requires final_run_reference_at.")
        if set(config["allocations"]) != {"AAPL", "MSFT", "NVDA", "AMZN", "TSLA"}:
            raise EvaluationInputError("Official portfolio allocations must cover AAPL, MSFT, NVDA, AMZN, and TSLA exactly.")
        expected_allocations = {ticker: 2_000.0 for ticker in ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")}
        if float(config["starting_capital"]) != 10_000.0 or {
            ticker: float(value) for ticker, value in config["allocations"].items()
        } != expected_allocations:
            raise EvaluationInputError("Official configuration must use $10,000 starting capital and $2,000 per stock.")
        if float(config["transaction_cost_rate"]) != 0.001 or float(config["slippage_rate"]) != 0.0:
            raise EvaluationInputError("Official transaction settings must use 0.10% per side and 0% additional slippage.")
        if float(config["confidence_band"]) != 0.05:
            raise EvaluationInputError("Official low-confidence band must be inclusive ±0.05 of each applicable threshold.")
    try:
        for source, period in config["expected_periods_by_source"].items():
            if source not in KNOWN_SOURCES:
                raise EvaluationInputError(f"Unsupported configured prediction source: {source!r}.")
            if not isinstance(period, dict) or not {"start_date", "end_date", "session_count"} <= set(period):
                raise EvaluationInputError(
                    f"Each {source} period needs start_date, end_date, and session_count."
                )
            start, end = date.fromisoformat(period["start_date"]), date.fromisoformat(period["end_date"])
            count = int(period["session_count"])
            actual_count = len(sessions(start, end))
            if count <= 0 or count != actual_count:
                raise EvaluationInputError(
                    f"Configured {source} session_count {count} does not match its exchange-calendar count {actual_count}."
                )
    except (TypeError, ValueError) as error:
        if isinstance(error, EvaluationInputError):
            raise
        raise EvaluationInputError(f"Invalid source-specific evaluation period: {error}") from error
    if not config["expected_periods_by_source"]:
        raise EvaluationInputError("Configure at least one source-specific evaluation period.")
    if config["evaluation_kind"] in {"official", PROVISIONAL_KIND}:
        if REPLAY_SOURCE not in config["expected_periods_by_source"]:
            raise EvaluationInputError("Official configuration requires a historical_reconstruction period.")
        try:
            reference = datetime.fromisoformat(config["final_run_reference_at"])
        except (TypeError, ValueError) as error:
            raise EvaluationInputError("final_run_reference_at must be a valid timezone-aware timestamp.") from error
        if reference.utcoffset() is None:
            raise EvaluationInputError("final_run_reference_at must include a timezone.")
        last_sessions = _last21_completed_sessions(reference)
        historical = config["expected_periods_by_source"][REPLAY_SOURCE]
        if (int(historical["session_count"]) != 21
                or historical["start_date"] != last_sessions[0].isoformat()
                or historical["end_date"] != last_sessions[-1].isoformat()):
            raise EvaluationInputError(
                "Official historical period must match the last 21 completed XNYS sessions before final_run_reference_at."
            )
    try:
        _profitability_config(config, next(iter(config["expected_periods_by_source"])), "validation", datetime.now(timezone.utc))
    except (KeyError, TypeError, ValueError) as error:
        raise EvaluationInputError(f"Invalid profitability configuration: {error}") from error
    return config


def _last21_completed_sessions(reference: datetime) -> tuple[date, ...]:
    """Return the latest 21 sessions whose close and 8:15 p.m. New York cutoff passed."""
    if reference.utcoffset() is None:
        raise EvaluationInputError("final_run_reference_at must include a timezone.")
    last_calendar_day = reference.astimezone(NEW_YORK).date()
    schedule = sessions(last_calendar_day - timedelta(days=60), last_calendar_day)
    available = completed_sessions(schedule, reference)
    if len(available) < 21:
        raise EvaluationInputError("Cannot derive 21 completed XNYS sessions before final_run_reference_at.")
    return tuple(available.index[-21:])


def _read_only_connection(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise EvaluationInputError("configured market cache does not exist or is not a regular file")
    try:
        uri = path.resolve().as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True)
        connection.row_factory = sqlite3.Row
        return connection
    except (OSError, sqlite3.Error) as error:
        raise EvaluationInputError("configured market cache is unreadable or cannot be opened read-only") from error


def _validate_cache_schema(connection: sqlite3.Connection) -> None:
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    missing_tables = set(REQUIRED_CACHE_COLUMNS) - tables
    if missing_tables:
        raise EvaluationInputError(f"Market cache is missing tables: {', '.join(sorted(missing_tables))}.")
    for table, required in REQUIRED_CACHE_COLUMNS.items():
        columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        missing_columns = required - columns
        if missing_columns:
            raise EvaluationInputError(
                f"Market cache table {table} is missing columns: {', '.join(sorted(missing_columns))}."
            )


def _source_sessions(config: dict[str, Any], source: str) -> tuple[date, ...]:
    period = config["expected_periods_by_source"][source]
    return tuple(sessions(date.fromisoformat(period["start_date"]),
                          date.fromisoformat(period["end_date"])).index)


def _source_timing(row: pd.Series) -> tuple[bool, str | None]:
    target = row.target_date
    origin = row.origin_date
    if origin is None or pd.isna(origin):
        return False, "origin_date_missing"
    schedule = sessions(origin, target)
    target_row = schedule.loc[target]
    available_at = {day: value.to_pydatetime() for day, value in schedule.available_at.items()}
    return _timing_eligibility(row, target, target_row.opens_at.to_pydatetime(), available_at)


def _coverage_counts(frame: pd.DataFrame, config: dict[str, Any]) -> dict[tuple[str, str], dict[str, int | float]]:
    results: dict[tuple[str, str], dict[str, int | float]] = {}
    tickers = tuple(str(ticker).upper() for ticker in config["allocations"])
    models = (config["primary_model"], config["comparison_model"])
    for source in config["expected_periods_by_source"]:
        expected = len(tickers) * len(_source_sessions(config, source))
        target_days = set(_source_sessions(config, source))
        for model in models:
            rows = frame.loc[
                frame.model.eq(model) & frame.source_type.eq(source)
                & frame.ticker.isin(tickers) & frame.target_date.isin(target_days)
            ].drop_duplicates(
                ["ticker", "target_date", "model", "source_type"], keep="first",
            )
            supplied = len(rows)
            eligible = int(rows.timing_eligible.sum()) if "timing_eligible" in rows else int(rows._timing_ok.sum())
            scored = int(rows.scoring_eligible.sum()) if "scoring_eligible" in rows else int(rows._scoring_ok.sum())
            missing = max(expected - supplied, 0)
            excluded = max(supplied - eligible, 0)
            unscored = max(eligible - scored, 0)
            results[(model, source)] = {
                "expected": expected,
                "supplied": supplied,
                "eligible": eligible,
                "scored": scored,
                "missing": missing,
                "excluded": excluded,
                "unscored": unscored,
                "coverage_rate": 100.0 * scored / expected if expected else 0.0,
            }
    return results


def _historical_accuracy_reference(
    path: Path | None, predictions: pd.DataFrame, target_days: set[date], *, official: bool,
) -> tuple[str, int, tuple[dict[str, Any], ...], list[str], list[str]]:
    """Compare historical per-prediction accuracy rows using stable identity keys."""
    if path is None:
        if official:
            return "not_supplied", 0, (), ["official validation requires the historical accuracy reference CSV"], []
        return "not_supplied", 0, (), [], ["historical accuracy reference was not supplied; reconciliation is unverified"]
    if not path.is_file():
        return "unreadable", 0, (), ["historical accuracy reference is missing or unreadable"], []
    try:
        reference = pd.read_csv(path)
    except (OSError, ValueError, pd.errors.ParserError):
        return "unreadable", 0, (), ["historical accuracy reference is missing or unreadable"], []
    missing = ACCURACY_REFERENCE_REQUIRED - set(reference.columns)
    if missing:
        return "invalid_schema", 0, (), [
            "historical accuracy reference is missing required columns: " + ", ".join(sorted(missing))
        ], []
    try:
        normalized = _normalize_predictions(reference)
        normalized = normalized.loc[
            normalized.source_type.eq(REPLAY_SOURCE) & normalized.target_date.isin(target_days)
        ].copy()
    except (TypeError, ValueError):
        return "invalid_schema", 0, (), ["historical accuracy reference contains invalid prediction fields"], []
    if normalized.duplicated(["ticker", "origin_date", "target_date", "model", "source_type"]).any():
        return "duplicate_keys", 0, (), ["historical accuracy reference contains duplicate prediction keys"], []
    current = predictions.loc[
        predictions.source_type.eq(REPLAY_SOURCE) & predictions.target_date.isin(target_days)
    ].copy()
    key_columns = ["ticker", "origin_date", "target_date", "model", "source_type"]
    current_by_key = {tuple(row[key] for key in key_columns): row for _, row in current.iterrows()}
    reference_by_key = {tuple(row[key] for key in key_columns): row for _, row in normalized.iterrows()}
    mismatches: list[dict[str, Any]] = []
    if set(current_by_key) != set(reference_by_key):
        for key in sorted(set(current_by_key) ^ set(reference_by_key), key=str):
            mismatches.append({"prediction_key": tuple(map(str, key)), "reason": "record_missing_from_one_side"})
    matched = 0
    for key in sorted(set(current_by_key) & set(reference_by_key), key=str):
        current_row, reference_row = current_by_key[key], reference_by_key[key]
        current_has_outcome = pd.notna(current_row.actual_up)
        reference_has_outcome = pd.notna(reference_row.actual_up)
        current_correct = (
            bool(current_row.predicted_up) == bool(current_row.actual_up)
            if current_has_outcome else None
        )
        reference_correct = bool(reference_row.correct) if pd.notna(reference_row.correct) else None
        if (bool(current_row.predicted_up) != bool(reference_row.predicted_up)
                or current_has_outcome != reference_has_outcome
                or (current_has_outcome and bool(current_row.actual_up) != bool(reference_row.actual_up))
                or (current_correct is None) != (reference_correct is None)
                or (current_correct is not None and current_correct != reference_correct)):
            mismatches.append({
                "prediction_key": tuple(map(str, key)),
                "reason": "prediction_outcome_or_correctness_differs",
            })
        else:
            matched += 1
    status = "matched" if not mismatches else "mismatch"
    errors = ["historical accuracy reference mismatch: one or more records do not match"] if mismatches else []
    return status, matched, tuple(mismatches), errors, []


def validate_files(cache_path: str | Path, prediction_path: str | Path,
                   config_path: str | Path,
                   historical_accuracy_reference_path: str | Path | None = None) -> ValidationReport:
    """Validate schemas, snapshot identity, outcomes, timing and coverage only."""
    cache, prediction_file, config_file = map(Path, (cache_path, prediction_path, config_path))
    accuracy_reference = Path(historical_accuracy_reference_path) if historical_accuracy_reference_path else None
    config = _load_config(config_file)
    errors: list[str] = []
    warnings: list[str] = []
    if not prediction_file.is_file():
        raise EvaluationInputError("prediction records file is missing or unreadable")
    try:
        raw = pd.read_csv(prediction_file)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        raise EvaluationInputError("prediction records file is missing, unreadable, or malformed") from error
    missing_columns = PREDICTION_REQUIRED - set(raw.columns)
    if missing_columns:
        raise EvaluationInputError(
            f"Prediction records are missing required columns: {', '.join(sorted(missing_columns))}."
        )
    supplied_sources = raw.source_type.astype("string").str.strip()
    if supplied_sources.isna().any() or not supplied_sources.isin(KNOWN_SOURCES).all():
        errors.append(
            "Every prediction must explicitly use source_type 'historical_reconstruction' or 'live_forecast'"
        )
    if raw.empty:
        warnings.append("no prediction records were supplied; configured model/source groups have zero coverage")
    try:
        frame = _normalize_predictions(raw)
    except (TypeError, ValueError) as error:
        raise EvaluationInputError(f"Invalid prediction records: {error}") from error
    expected_models = {config["primary_model"], config["comparison_model"]}
    observed_models = set(frame.model.astype(str))
    unknown_models = observed_models - expected_models
    if unknown_models:
        errors.append(f"unconfigured model identifiers: {', '.join(sorted(unknown_models))}")
    missing_models = expected_models - observed_models
    if missing_models and not frame.empty:
        for model in sorted(missing_models):
            role = "primary" if model == config["primary_model"] else "comparison"
            errors.append(f"configured {role} model {model!r} unavailable; no exact prediction identifier found")
    if frame.empty:
        errors.append("no prediction records; exact configured model identifiers cannot be verified")
    sources = set(config["expected_periods_by_source"])
    observed_sources = set(frame.source_type.astype(str))
    if observed_sources - sources:
        errors.append(f"source_type not configured: {', '.join(sorted(observed_sources - sources))}")
    if frame.duplicated(["ticker", "target_date", "model", "source_type"]).any():
        errors.append("duplicate ticker/target_date/model/source_type predictions would inflate coverage")
    ticker_set = {str(ticker).upper() for ticker in config["allocations"]}
    observed_tickers = set(frame.ticker.astype(str))
    if observed_tickers - ticker_set:
        errors.append(f"prediction tickers outside configured portfolio: {', '.join(sorted(observed_tickers - ticker_set))}")
    missing_tickers = ticker_set - observed_tickers
    if missing_tickers and not frame.empty:
        errors.append(f"ticker coverage missing configured tickers: {', '.join(sorted(missing_tickers))}")
    source_days = {source: set(_source_sessions(config, source)) for source in sources}
    for source, target_days in source_days.items():
        source_rows = frame.loc[frame.source_type.eq(source)]
        if not source_rows.loc[~source_rows.target_date.isin(target_days)].empty:
            errors.append(f"{source} predictions fall outside its configured evaluation dates")
        if source_rows.empty:
            warnings.append(f"{source} has no prediction records; its configured coverage will be zero")

    try:
        snapshot_start = date.fromisoformat(config["snapshot_start"])
        snapshot_end = date.fromisoformat(config["snapshot_end"])
        snapshot_as_of = datetime.fromisoformat(config["snapshot_as_of"])
    except (TypeError, ValueError) as error:
        raise EvaluationInputError("snapshot start/end or timezone-aware snapshot_as_of is invalid") from error
    if snapshot_as_of.utcoffset() is None:
        raise EvaluationInputError("snapshot_as_of must include a timezone.")
    configured_sessions = set().union(*source_days.values()) if source_days else set()
    if configured_sessions and (min(configured_sessions) < snapshot_start or max(configured_sessions) > snapshot_end):
        errors.append("snapshot date range does not contain all configured source evaluation periods")
    cache_hash: str | None = None
    snapshots: dict[str, MarketSnapshot] = {}
    try:
        cache_hash = _sha256(cache)
        if cache_hash != str(config["approved_cache_sha256"]).lower():
            errors.append("market cache SHA-256 does not match approved_cache_sha256")
        with closing(_read_only_connection(cache)) as connection:
            _validate_cache_schema(connection)
            full_schedule = sessions(snapshot_start, snapshot_end)
            eligible = tuple(completed_sessions(full_schedule, snapshot_as_of).index)
            if not configured_sessions.issubset(set(eligible)):
                errors.append("snapshot cutoff does not include every configured evaluation session")
            if not eligible:
                errors.append("snapshot has no completed and published XNYS sessions")
            for ticker in ticker_set:
                try:
                    snapshots[ticker] = _snapshot(
                        connection, ticker, (ticker, "SPY"), eligible,
                        snapshot_start, snapshot_end, snapshot_as_of, None,
                    )
                except Exception as error:
                    errors.append(f"cannot build validated {ticker}/SPY snapshot: {error}")
    except (EvaluationInputError, OSError, sqlite3.Error) as error:
        errors.append(f"market cache validation failed: {error}")

    snapshot_ids: dict[str, str] = {}
    for ticker, snapshot in snapshots.items():
        snapshot_ids[ticker] = snapshot.snapshot_id
        if config["expected_snapshot_ids"].get(ticker) != snapshot.snapshot_id:
            errors.append(f"snapshot ID mismatch for {ticker}")

    threshold_unavailable_count = 0
    if not frame.empty:
        for _, row in frame.iterrows():
            ticker, model = str(row.ticker), str(row.model)
            if ticker in snapshot_ids and str(row.snapshot_id) != snapshot_ids[ticker]:
                errors.append(f"prediction snapshot ID mismatch for {ticker} {row.target_date}")
            declared_version = _configured_model_version(config, ticker, model)
            if (
                not isinstance(declared_version, str)
                or not declared_version.strip()
                or str(row.model_version) != declared_version
            ):
                errors.append(
                    f"model version mismatch or unavailable for exact model {model} ({ticker})"
                )
            configured_threshold = config["model_thresholds"].get(ticker, {}).get(model)
            record_threshold = row.threshold
            try:
                configured_threshold = float(configured_threshold) if pd.notna(configured_threshold) else None
                record_threshold = float(record_threshold) if pd.notna(record_threshold) else None
            except (TypeError, ValueError):
                errors.append(f"invalid threshold value for {ticker}/{model}")
                continue
            if configured_threshold is not None and record_threshold is not None and not isclose(
                configured_threshold, record_threshold, rel_tol=0, abs_tol=1e-12,
            ):
                errors.append(f"prediction threshold mismatch for {ticker}/{model}")
            if configured_threshold is None and record_threshold is None:
                threshold_unavailable_count += 1

    timing_flags: list[bool] = []
    timing_reasons: list[str | None] = []
    for _, row in frame.iterrows():
        try:
            timing_ok, reason = _source_timing(row)
        except Exception:
            timing_ok, reason = False, "target_or_origin_not_in_XNYS_calendar"
        timing_flags.append(timing_ok)
        timing_reasons.append(reason)
    frame["_timing_ok"] = timing_flags
    frame["_timing_reason"] = timing_reasons
    frame["_scoring_ok"] = frame._timing_ok & frame.actual_up.notna()
    late = frame.loc[~frame._timing_ok]
    if not late.empty:
        reasons = sorted(set(late._timing_reason.dropna().astype(str)))
        warnings.append(f"{len(late)} prediction(s) fail timing eligibility and will be excluded: {', '.join(reasons)}")
    if threshold_unavailable_count:
        warnings.append(f"{threshold_unavailable_count} prediction(s) have no applicable threshold; confidence is unavailable")

    outcome_mismatches: list[dict[str, Any]] = []
    outcome_checked_count = 0
    outcome_unverifiable_count = 0
    outcome_map: dict[tuple[str, date, date], bool] = {}
    for ticker, snapshot in snapshots.items():
        try:
            schedule = sessions(snapshot.start, snapshot.end)
            features = build_features(snapshot, schedule)
            for origin, feature_row in features.iterrows():
                target = feature_row.target_date
                actual = feature_row.actual_up
                if pd.notna(target) and pd.notna(actual):
                    outcome_map[(ticker, origin, target)] = bool(actual)
        except Exception as error:
            errors.append(f"cannot derive split-consistent actual outcomes for {ticker}: {error}")
    for _, row in frame.iterrows():
        if pd.isna(row.actual_up):
            continue
        key = (str(row.ticker), row.origin_date, row.target_date)
        expected_actual = outcome_map.get(key)
        if expected_actual is None:
            outcome_unverifiable_count += 1
            errors.append(
                f"actual_up cannot be verified against split-adjusted market closes for {row.ticker} {row.target_date}"
            )
            continue
        outcome_checked_count += 1
        if bool(row.actual_up) != expected_actual:
            outcome_mismatches.append({
                "ticker": str(row.ticker), "origin_date": str(row.origin_date),
                "target_date": str(row.target_date), "model": str(row.model),
                "source_type": str(row.source_type), "supplied_actual_up": bool(row.actual_up),
                "market_actual_up": expected_actual,
            })
    if outcome_mismatches:
        errors.extend(
            f"actual_up mismatch for {item['ticker']} {item['target_date']} "
            f"({item['model']}, {item['source_type']})"
            for item in outcome_mismatches
        )
    actual_outcome_status = (
        "mismatch" if outcome_mismatches else
        "unverifiable" if outcome_unverifiable_count else
        "matched" if outcome_checked_count else "unverified"
    )
    if threshold_unavailable_count:
        warnings.append("low-confidence flags are unavailable where both the record and config omit a threshold")

    if not frame.empty and snapshots:
        for ticker, snapshot in snapshots.items():
            for target in set().union(*source_days.values()):
                if target in snapshot.missing_sessions.get(ticker, ()):
                    warnings.append(f"missing required evaluation prices for {ticker} {target}")
                else:
                    bar = next((b for b in snapshot.rows.bars if b.symbol.upper() == ticker and b.session == target), None)
                    if bar is not None and _bar_problem(bar):
                        warnings.append(f"invalid required evaluation price for {ticker} {target}: {_bar_problem(bar)}")

    # Do not trust coverage flags supplied by the provisional prediction export.
    counts = _coverage_counts(
        frame.drop(columns=["timing_eligible", "scoring_eligible"], errors="ignore")
        if config["evaluation_kind"] == PROVISIONAL_KIND else frame, config,
    )
    for (model, source), row_counts in counts.items():
        if row_counts["missing"]:
            warnings.append(f"{model}/{source} is missing {row_counts['missing']} expected predictions")
    reference_source = REPLAY_SOURCE in sources
    reference_days = source_days.get(REPLAY_SOURCE, set())
    accuracy_status, accuracy_matched, accuracy_mismatches, accuracy_errors, accuracy_warnings = (
        _historical_accuracy_reference(accuracy_reference, frame, reference_days,
                                       official=config["evaluation_kind"] == "official")
        if reference_source else ("not_applicable", 0, (), [], [])
    )
    errors.extend(accuracy_errors)
    warnings.extend(accuracy_warnings)
    if config["evaluation_kind"] == PROVISIONAL_KIND:
        if len(frame) != 210 or any(
            row["expected"] != 105 or row["supplied"] != 105
            or row["eligible"] != 105 or row["scored"] != 105
            for row in counts.values()
        ) or not frame._scoring_ok.all():
            errors.append("Provisional evaluation requires all 210 eligible, scored predictions.")
        if actual_outcome_status != "matched" or outcome_checked_count != 210:
            errors.append("Provisional evaluation requires 210 independently verified market outcomes.")
        if accuracy_status != "matched" or accuracy_matched != 210:
            errors.append("Provisional evaluation requires all 210 historical accuracy reference matches.")
        if threshold_unavailable_count or frame.threshold.isna().any() or frame.probability_up.isna().any():
            errors.append("Provisional evaluation requires recorded probabilities and thresholds for every row.")
        if not frame.predicted_up.eq(frame.probability_up.gt(pd.to_numeric(frame.threshold, errors="coerce"))).all():
            errors.append("Provisional prediction direction conflicts with its recorded probability and threshold.")
        if warnings:
            errors.append("Provisional evaluation requires a warning-free readiness report.")
    ticker_counts = {ticker: int(frame.ticker.eq(ticker).sum()) for ticker in sorted(ticker_set)}
    versions = {
        model: tuple(sorted(frame.loc[frame.model.eq(model), "model_version"].dropna().astype(str).unique()))
        for model in sorted(observed_models)
    }
    return ValidationReport(
        ready=not errors, errors=tuple(dict.fromkeys(errors)), warnings=tuple(dict.fromkeys(warnings)),
        model_ids=tuple(sorted(observed_models)), source_types=tuple(sorted(observed_sources)),
        prediction_count=len(frame), ticker_counts=ticker_counts,
        timing_ineligible_count=int((~frame._timing_ok).sum()), coverage_by_model_source=counts,
        cache_sha256=cache_hash, snapshot_ids=snapshot_ids,
        evaluation_sessions_by_source={source: tuple(day.isoformat() for day in sorted(days))
                                       for source, days in source_days.items()},
        model_versions=versions, threshold_unavailable_count=threshold_unavailable_count,
        outcome_checked_count=outcome_checked_count,
        outcome_mismatch_count=len(outcome_mismatches),
        outcome_mismatches=tuple(outcome_mismatches), actual_outcome_status=actual_outcome_status,
        actual_accuracy_reference_status=accuracy_status,
        accuracy_reference_matched_count=accuracy_matched,
        accuracy_reference_mismatch_count=len(accuracy_mismatches),
        accuracy_reference_mismatches=accuracy_mismatches,
        data_snapshot_reference=str(config["data_snapshot_reference"]),
        final_run_reference_at=config.get("final_run_reference_at"),
        configured_model_thresholds=config.get("model_thresholds", {}),
    )


def _configured_model_version(config: dict[str, Any], ticker: str, model: str) -> Any:
    """Resolve the exact model/ticker artifact version without silent fallback.

    `model_versions_by_ticker` (ticker -> model -> version) is authoritative
    when supplied. Otherwise, `model_versions` supports the legacy flat
    model -> version form and the newer model -> ticker -> version form.
    Missing entries in either nested form never fall back to another mapping.
    """
    ticker_versions = config.get("model_versions_by_ticker")
    if ticker_versions is not None:
        model_versions = ticker_versions.get(ticker)
        if not isinstance(model_versions, dict):
            return None
        return model_versions.get(model)
    configured_version = config.get("model_versions", {}).get(model)
    if isinstance(configured_version, dict):
        return configured_version.get(ticker)
    return configured_version


def _profitability_config(config: dict[str, Any], source: str, revision: str,
                          run_timestamp: datetime | None = None) -> ProfitabilityConfig:
    period = config["expected_periods_by_source"][source]
    thresholds = {
        (ticker, model): value
        for ticker, models in config["model_thresholds"].items()
        for model, value in models.items()
    }
    return ProfitabilityConfig(
        starting_capital=float(config["starting_capital"]),
        allocations=config["allocations"],
        transaction_cost_rate=float(config["transaction_cost_rate"]),
        slippage_rate=float(config["slippage_rate"]),
        confidence_band=float(config["confidence_band"]),
        primary_model=str(config["primary_model"]),
        comparison_model=str(config["comparison_model"]),
        model_thresholds=thresholds,
        start_date=date.fromisoformat(period["start_date"]),
        end_date=date.fromisoformat(period["end_date"]),
        run_timestamp=run_timestamp or datetime.now(timezone.utc),
        run_id=str(config["run_id"]), run_label=str(config["run_label"]),
        configuration_version=str(config["configuration_version"]),
        code_revision=revision,
        data_cutoff_at=datetime.fromisoformat(config["data_cutoff_at"]),
    )


def _git_revision() -> tuple[str, bool]:
    import subprocess

    root = Path(__file__).resolve().parents[1]
    try:
        revision = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
            capture_output=True, text=True,
        ).stdout.strip()
        dirty = bool(subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain"], check=True,
            capture_output=True, text=True,
        ).stdout.strip())
        return revision, dirty
    except (OSError, subprocess.CalledProcessError):
        return "unavailable", True


def _combine_results(results: list[ProfitabilityResult], coverage: dict[tuple[str, str], dict[str, int | float]],
                     config: dict[str, Any], predictions: pd.DataFrame,
                     gross_metrics: dict[tuple[str, str], dict[str, float | None]]) -> ProfitabilityResult:
    if not results:
        raise EvaluationInputError("No configured prediction source has executable records.")
    combine = lambda name: pd.concat([getattr(result, name) for result in results], ignore_index=True)
    summary = combine("summary")
    existing = {(str(row.model), str(row.source_type)) for _, row in summary.iterrows()}
    for (model, source), values in coverage.items():
        if (model, source) not in existing:
            summary = pd.concat([summary, pd.DataFrame([{
                "model": model, "role": "primary" if model == config["primary_model"] else "comparison",
                "source_type": source, "start_date": config["expected_periods_by_source"][source]["start_date"],
                "end_date": config["expected_periods_by_source"][source]["end_date"],
                "sample_size": 0, "scored_predictions": 0, "correct_predictions": 0,
                "incorrect_predictions": 0, "directional_accuracy": pd.NA,
                "strategy_net_profit_loss": pd.NA, "strategy_net_return": pd.NA,
                "benchmark_net_profit_loss": pd.NA, "benchmark_net_return": pd.NA,
                "excess_return_percentage_points": pd.NA, "complete": False,
            }])], ignore_index=True)
    coverage_columns = {
        "expected_prediction_count": "expected", "supplied_prediction_count": "supplied",
        "eligible_prediction_count": "eligible", "scored_prediction_count": "scored",
        "missing_prediction_count": "missing", "excluded_prediction_count": "excluded",
        "unscored_prediction_count": "unscored", "coverage_rate": "coverage_rate",
    }
    for output, key in coverage_columns.items():
        summary[output] = [coverage.get((str(row.model), str(row.source_type)), {}).get(key, 0)
                           for _, row in summary.iterrows()]
    summary["expected_session_count"] = [
        len(_source_sessions(config, str(row.source_type))) for _, row in summary.iterrows()
    ]
    summary["strategy_gross_return"] = [
        gross_metrics.get((str(row.model), str(row.source_type)), {}).get("return", pd.NA)
        for _, row in summary.iterrows()
    ]
    summary["strategy_gross_profit_loss"] = [
        gross_metrics.get((str(row.model), str(row.source_type)), {}).get("profit_loss", pd.NA)
        for _, row in summary.iterrows()
    ]
    summary["incorrect_predictions"] = summary["scored_prediction_count"] - summary["correct_predictions"].fillna(0)
    exclusions = combine("exclusions")
    present = {(str(row.ticker), row.target_date, str(row.model), str(row.source_type))
               for _, row in predictions.iterrows()}
    missing_rows = []
    for source in config["expected_periods_by_source"]:
        for model in (config["primary_model"], config["comparison_model"]):
            for ticker in config["allocations"]:
                for target in _source_sessions(config, source):
                    if (str(ticker), target, str(model), str(source)) not in present:
                        missing_rows.append({
                            "ticker": ticker, "target_date": target, "model": model,
                            "source_type": source, "reason": "prediction_missing",
                        })
    if missing_rows:
        exclusions = pd.concat([exclusions, pd.DataFrame(missing_rows)], ignore_index=True)
    if not exclusions.empty:
        exclusion_keys = [name for name in ("ticker", "target_date", "model", "source_type", "reason")
                          if name in exclusions.columns]
        exclusions = exclusions.drop_duplicates(exclusion_keys, keep="first")
    complete = bool(results) and all(result.complete for result in results)
    complete = complete and all(
        bool(row.complete) for _, row in summary.iterrows()
    )
    return ProfitabilityResult(
        summary=summary, prediction_records=combine("prediction_records"),
        trade_ledger=combine("trade_ledger"), daily_portfolio=combine("daily_portfolio"),
        benchmark_daily=combine("benchmark_daily"),
        benchmark_performance=combine("benchmark_performance"), exclusions=exclusions,
        low_confidence=combine("low_confidence"), complete=complete,
        incomplete_reasons=tuple(dict.fromkeys(reason for result in results for reason in result.incomplete_reasons)),
    )


def run_files(cache_path: str | Path, prediction_path: str | Path, config_path: str | Path,
              output_dir: str | Path, *, official_authorized: bool = False,
              provisional_authorized: bool = False,
              historical_accuracy_reference_path: str | Path | None = None) -> ProfitabilityResult:
    """Run the existing calculator and write separate, checksummed result files."""
    cache, prediction_file, config_file, output = map(Path, (cache_path, prediction_path, config_path, output_dir))
    config = _load_config(config_file)
    if output.exists():
        raise EvaluationInputError(f"Output directory already exists; refusing to overwrite: {output}")
    if provisional_authorized and config["evaluation_kind"] != PROVISIONAL_KIND:
        raise EvaluationInputError("Provisional confirmation requires a provisional configuration.")
    if config["evaluation_kind"] == PROVISIONAL_KIND:
        if not provisional_authorized or official_authorized:
            raise EvaluationInputError("Provisional execution requires its own confirmation, never official confirmation.")
        if not output.name.lower().startswith("provisional-") or any(
            part.lower() == "official" or part.lower().startswith(("official-", "synthetic-", "backtesting-dry-run"))
            for part in output.parts
        ):
            raise EvaluationInputError("Provisional outputs need a separate provisional- directory.")
    elif config["evaluation_kind"] == "official":
        if config.get("official_evaluation_authorized") is not True or not official_authorized:
            raise EvaluationInputError(
                "Official execution requires separate approval in the frozen config and an explicit CLI confirmation."
            )
        if any("synthetic" in part.lower() or "backtesting-dry-run" in part.lower()
               or part.lower().startswith("provisional-") for part in output.parts):
            raise EvaluationInputError("Official outputs cannot be written into the synthetic dry-run folder.")
    elif ("official" in {part.lower() for part in output.parts}
          or not ("synthetic" in output.name.lower() or "dry-run" in output.name.lower())):
        raise EvaluationInputError(
            "Synthetic outputs need a separate directory labeled synthetic or dry-run, not official."
        )
    accuracy_reference = Path(historical_accuracy_reference_path) if historical_accuracy_reference_path else None
    try:
        initial_hashes = {
            "market_cache": _sha256(cache), "predictions": _sha256(prediction_file),
            "configuration": _sha256(config_file),
        }
        if accuracy_reference is not None:
            initial_hashes["historical_accuracy_reference"] = _sha256(accuracy_reference)
    except OSError as error:
        raise EvaluationInputError("One or more configured evaluation inputs are missing or unreadable.") from error
    report = validate_files(cache, prediction_file, config_file, accuracy_reference)
    if not report.ready:
        raise EvaluationInputError("Inputs are not ready: " + "; ".join(report.errors))
    frame = _normalize_predictions(pd.read_csv(prediction_file))
    revision, dirty = _git_revision()
    if config["evaluation_kind"] == "official" and dirty:
        raise EvaluationInputError("Official evaluation requires a clean, committed source revision.")
    if config["evaluation_kind"] == PROVISIONAL_KIND and (dirty or revision == "unavailable"):
        raise EvaluationInputError("Provisional evaluation requires a clean, committed source revision.")
    snapshots: dict[str, MarketSnapshot] = {}
    snapshot_start, snapshot_end = date.fromisoformat(config["snapshot_start"]), date.fromisoformat(config["snapshot_end"])
    snapshot_as_of = datetime.fromisoformat(config["snapshot_as_of"])
    with closing(_read_only_connection(cache)) as connection:
        eligible = tuple(completed_sessions(sessions(snapshot_start, snapshot_end), snapshot_as_of).index)
        for ticker in config["allocations"]:
            snapshots[ticker] = _snapshot(
                connection, ticker, (ticker, "SPY"), eligible, snapshot_start, snapshot_end,
                snapshot_as_of, None,
            )
    run_started_at = datetime.now(timezone.utc)
    results = []
    gross_metrics: dict[tuple[str, str], dict[str, float | None]] = {}
    for source in config["expected_periods_by_source"]:
        for model in (config["primary_model"], config["comparison_model"]):
            group_frame = frame.loc[frame.source_type.eq(source) & frame.model.eq(model)].copy()
            if group_frame.empty:
                continue
            net_config = _profitability_config(config, source, revision, run_started_at)
            group_result = run_profitability(
                group_frame, snapshots, net_config,
                model_identifiers=(model,),
            )
            gross_result = run_profitability(
                group_frame, snapshots,
                replace(net_config, transaction_cost_rate=0.0, slippage_rate=0.0),
                model_identifiers=(model,),
            )
            gross_summary = gross_result.summary.iloc[0]
            gross_metrics[(str(model), str(source))] = {
                "return": gross_summary.strategy_net_return,
                "profit_loss": gross_summary.strategy_net_profit_loss,
            }
            group_result.summary["role"] = "primary" if model == config["primary_model"] else "comparison"
            results.append(group_result)
    combined = _combine_results(results, report.coverage_by_model_source, config, frame, gross_metrics)
    if config["evaluation_kind"] == PROVISIONAL_KIND and not combined.complete:
        raise EvaluationInputError("Incomplete provisional financial calculation; no results published.")
    current_hashes = {
        "market_cache": _sha256(cache), "predictions": _sha256(prediction_file),
        "configuration": _sha256(config_file),
    }
    if accuracy_reference is not None:
        current_hashes["historical_accuracy_reference"] = _sha256(accuracy_reference)
    if current_hashes != initial_hashes:
        raise EvaluationInputError("An input changed during evaluation; refusing to write results.")
    output.mkdir(parents=True, exist_ok=False)
    frames = {
        "summary_scorecard.csv": combined.summary,
        "prediction_ledger.csv": combined.prediction_records,
        "trade_ledger.csv": combined.trade_ledger,
        "daily_portfolio.csv": combined.daily_portfolio,
        "benchmark_daily.csv": combined.benchmark_daily,
        "benchmark_performance.csv": combined.benchmark_performance,
        "exclusions.csv": combined.exclusions,
        "low_confidence.csv": combined.low_confidence,
    }
    for filename, table in frames.items():
        if config["evaluation_kind"] == PROVISIONAL_KIND:
            table = table.assign(
                evaluation_kind=PROVISIONAL_KIND,
                run_label=config["run_label"],
                official_evaluation_authorized=False,
            )
        table.to_csv(output / filename, index=False)
    manifest = {
        "evaluation_kind": config["evaluation_kind"], "run_id": config["run_id"],
        "run_label": config["run_label"], "configuration_version": config["configuration_version"],
        "data_snapshot_reference": config["data_snapshot_reference"],
        "final_run_reference_at": config.get("final_run_reference_at"),
        "source_revision": revision, "working_tree_dirty": dirty,
        "source_revision_is_final_test_commit": False,
        "run_timestamp_utc": run_started_at.isoformat(),
        "runtime": {"python": sys.version.split()[0], "platform": platform.platform()},
        "input_sha256": initial_hashes,
        "snapshot_ids": config["expected_snapshot_ids"],
        "models": {
            "primary": config["primary_model"],
            "comparison": config["comparison_model"],
            "versions": config.get("model_versions", {}),
            "versions_by_ticker": config.get("model_versions_by_ticker"),
            "thresholds_by_ticker": config["model_thresholds"],
        },
        "expected_periods_by_source": config["expected_periods_by_source"],
        "prediction_sources": list(config["expected_periods_by_source"]),
        "output_sha256": {name: _sha256(output / name) for name in frames},
        "validation_warnings": report.warnings,
        "actual_outcome_status": report.actual_outcome_status,
        "actual_outcome_checked_count": report.outcome_checked_count,
        "actual_outcome_mismatch_count": report.outcome_mismatch_count,
        "historical_accuracy_reference_status": report.actual_accuracy_reference_status,
        "historical_accuracy_reference_matched_count": report.accuracy_reference_matched_count,
        "historical_accuracy_reference_mismatch_count": report.accuracy_reference_mismatch_count,
        "threshold_unavailable_count": report.threshold_unavailable_count,
        "incomplete_reasons": combined.incomplete_reasons,
    }
    if config["evaluation_kind"] == PROVISIONAL_KIND:
        manifest.update({
            "official_evaluation_authorized": False,
            "provenance_limitations": config["provenance_limitations"],
            "model_artifacts_reloaded": False,
            "historical_vintages_verified": False,
            "snapshot_as_of": config["snapshot_as_of"],
            "data_cutoff_at": config["data_cutoff_at"],
            "data_retrieved_at": config.get("data_retrieved_at"),
        })
    (output / "reproducibility_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8",
    )
    return combined


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", required=True, help="Path to existing read-only SQLite market cache")
    parser.add_argument("--predictions", required=True, help="Path to existing prediction-record CSV")
    parser.add_argument("--config", required=True, help="Path to explicitly approved JSON configuration")
    parser.add_argument("--output-dir", required=True, help="New, separate output directory")
    parser.add_argument(
        "--historical-accuracy-reference",
        help="Historical per-prediction accuracy CSV used for record-level reconciliation",
    )
    parser.add_argument("--validate-only", action="store_true", help="Check readiness without calculating results")
    parser.add_argument(
        "--confirm-official-evaluation", action="store_true",
        help="Explicit second confirmation, required in addition to authorized official config.",
    )
    parser.add_argument(
        "--confirm-provisional-retrospective", action="store_true",
        help="Explicit confirmation for non-official historical calculations only.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.validate_only:
            report = validate_files(
                args.cache, args.predictions, args.config,
                args.historical_accuracy_reference,
            )
            print(json.dumps(report.to_dict(), indent=2, default=str))
            return 0 if report.ready else 2
        result = run_files(
            args.cache, args.predictions, args.config, args.output_dir,
            official_authorized=args.confirm_official_evaluation,
            provisional_authorized=args.confirm_provisional_retrospective,
            historical_accuracy_reference_path=args.historical_accuracy_reference,
        )
        print(f"Wrote {len(result.summary)} model/source scorecard rows to {args.output_dir}")
        print(f"Financial results complete: {result.complete}")
        return 0
    except EvaluationInputError as error:
        if args.validate_only:
            print(json.dumps({"ready": False, "errors": [str(error)], "warnings": []}, indent=2))
        else:
            print(f"Evaluation runner: {error}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error, pd.errors.ParserError, ValueError, TypeError) as error:
        message = f"Input validation failed ({type(error).__name__}); inspect the supplied files and configuration."
        if args.validate_only:
            print(json.dumps({"ready": False, "errors": [message], "warnings": []}, indent=2))
        else:
            print(f"Evaluation runner: {message}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
