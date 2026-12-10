"""Point-in-time reconstruction from approved, frozen per-ticker artifacts.

This module creates historical prediction records only. Profitability remains
the responsibility of ``scripts.backtesting_evaluation``.
"""

from __future__ import annotations

from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import date, datetime
import hashlib
from importlib import metadata as package_metadata
import json
from pathlib import Path
import pickle
import re
import subprocess
import sys
from typing import Any

import pandas as pd

from quantsight.data import MarketSnapshot, _snapshot
from quantsight.features import build_features
from quantsight.optimization import score_frozen
from quantsight.optimization_features import build_optimization_features
from quantsight.provider import MARKET_PROXY
from quantsight.sessions import completed_sessions, sessions
from scripts import backtesting_evaluation as evaluation


RECONSTRUCTION_SOURCE = "historical_reconstruction"
PORTFOLIO_TICKERS = ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")
MODEL_ARTIFACTS_FIELD = "model_artifacts_by_ticker"


class ReconstructionInputError(ValueError):
    """An input cannot safely produce historical prediction records."""


@dataclass(frozen=True)
class FrozenModelArtifact:
    """One verified model component from a ticker-specific frozen bundle."""

    ticker: str
    model_id: str
    version: str
    component: str
    family: str
    threshold: float
    training_cutoff: date
    latest_training_target: date
    training_snapshot_id: str
    artifact_sha256: str
    manifest_sha256: str
    supplementary_manifest_sha256: str | None
    model: dict[str, Any]
    manifest: dict[str, Any]


@dataclass(frozen=True)
class ReconstructionValidationReport:
    """Structured readiness result; validation never writes prediction output."""

    ready: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    evaluation_sessions: tuple[str, ...]
    expected_prediction_count: int
    feature_ready_slots: int
    missing_prediction_count: int
    cache_sha256: str | None
    snapshot_ids: dict[str, str]
    model_versions_by_ticker: dict[str, dict[str, str]]
    thresholds_by_ticker: dict[str, dict[str, float | None]]
    outcome_vintages_available: bool = False
    outcome_missing_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ReconstructionResult:
    """Prediction rows and provenance returned by a completed reconstruction."""

    predictions: pd.DataFrame
    exclusions: pd.DataFrame
    validation: ReconstructionValidationReport
    manifest: dict[str, Any]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _date(value: Any, label: str) -> date:
    try:
        return value if isinstance(value, date) and not isinstance(value, datetime) else date.fromisoformat(str(value))
    except (TypeError, ValueError) as error:
        raise ReconstructionInputError(f"{label} must be an ISO calendar date.") from error


def _component(manifest: dict[str, Any], frozen: dict[str, Any], name: str) -> tuple[dict, dict]:
    if name == "baseline":
        declared, model = manifest.get("baseline"), frozen.get("baseline")
    else:
        match = re.fullmatch(r"champion\[(\d+)\]", name)
        if not match:
            raise ReconstructionInputError("component must be 'baseline' or an exact champion[index] slot.")
        index = int(match.group(1))
        try:
            declared = manifest["champion"][index]
            model = frozen["champion"][index]
        except (KeyError, IndexError, TypeError) as error:
            raise ReconstructionInputError(f"configured artifact component {name!r} is unavailable.") from error
    if not isinstance(declared, dict) or not isinstance(model, dict):
        raise ReconstructionInputError(f"configured artifact component {name!r} is malformed.")
    return declared, model


def _runtime_environment() -> dict[str, str]:
    """Return library versions that affect loading and scoring frozen models."""
    package_names = {
        "pandas": "pandas",
        "numpy": "numpy",
        "scipy": "scipy",
        "scikit_learn": "scikit-learn",
    }
    try:
        versions = {key: package_metadata.version(package) for key, package in package_names.items()}
    except package_metadata.PackageNotFoundError as error:
        raise ReconstructionInputError(f"Required artifact runtime package is missing: {error.name}.") from error
    return {"python": sys.version.split()[0], **versions}


def _verify_artifact_environment(manifest: dict[str, Any], ticker: str, model_id: str) -> None:
    """Block artifact loading unless its complete recorded runtime matches."""
    recorded = manifest.get("environment")
    required = _runtime_environment()
    if not isinstance(recorded, dict):
        raise ReconstructionInputError(f"Artifact runtime compatibility metadata is missing for {ticker}/{model_id}.")
    missing = sorted(set(required) - set(recorded))
    if missing:
        raise ReconstructionInputError(
            f"Artifact runtime compatibility metadata lacks {', '.join(missing)} for {ticker}/{model_id}."
        )
    mismatches = [f"{name}: artifact={recorded[name]}, current={version}"
                  for name, version in required.items() if str(recorded[name]) != version]
    if mismatches:
        raise ReconstructionInputError(
            f"Artifact runtime is incompatible for {ticker}/{model_id} ({'; '.join(mismatches)})."
        )


def load_model_artifact(
    config_directory: str | Path,
    ticker: str,
    model_id: str,
    artifact_config: dict[str, Any],
    *,
    version: str,
    approved_threshold: float | None,
) -> FrozenModelArtifact:
    """Verify manifest and checksums before loading one approved frozen model.

    Artifact paths may be absolute or relative to the configuration directory.
    The configured checksum is an independent approval value; the checksum in
    the artifact's own manifest must match it as well.
    """
    ticker = str(ticker).strip().upper()
    if not ticker or not str(model_id).strip():
        raise ReconstructionInputError("Ticker and exact model identifier are required.")
    if not str(version).strip():
        raise ReconstructionInputError(f"A configured model version is required for {ticker}/{model_id}.")
    if approved_threshold is None:
        raise ReconstructionInputError(f"An approved threshold is unresolved for {ticker}/{model_id}.")
    try:
        threshold = float(approved_threshold)
    except (TypeError, ValueError) as error:
        raise ReconstructionInputError(f"Invalid approved threshold for {ticker}/{model_id}.") from error
    if not 0.0 <= threshold <= 1.0:
        raise ReconstructionInputError(f"Approved threshold for {ticker}/{model_id} must be between zero and one.")

    root = Path(config_directory)
    try:
        manifest_path = Path(artifact_config["manifest_path"])
        expected_manifest_sha = str(artifact_config["manifest_sha256"]).lower()
        artifact_path = Path(artifact_config["artifact_path"])
        expected_sha = str(artifact_config["sha256"]).lower()
        component_name = str(artifact_config["component"])
        expected_family = str(artifact_config["family"])
    except (KeyError, TypeError) as error:
        raise ReconstructionInputError(f"Artifact entry is incomplete for {ticker}/{model_id}.") from error
    if not manifest_path.is_absolute():
        manifest_path = root / manifest_path
    if not artifact_path.is_absolute():
        artifact_path = root / artifact_path
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
        raise ReconstructionInputError(f"Configured artifact checksum is invalid for {ticker}/{model_id}.")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_manifest_sha):
        raise ReconstructionInputError(f"Configured manifest checksum is invalid for {ticker}/{model_id}.")
    try:
        manifest_bytes = manifest_path.read_bytes()
    except OSError as error:
        raise ReconstructionInputError(f"Artifact manifest is missing, unreadable, or malformed for {ticker}/{model_id}.") from error
    if hashlib.sha256(manifest_bytes).hexdigest() != expected_manifest_sha:
        raise ReconstructionInputError(f"Artifact manifest checksum mismatch for {ticker}/{model_id}.")
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReconstructionInputError(f"Artifact manifest is missing, unreadable, or malformed for {ticker}/{model_id}.") from error
    if not isinstance(manifest, dict):
        raise ReconstructionInputError(f"Artifact manifest must be an object for {ticker}/{model_id}.")
    if str(manifest.get("ticker", "")).upper() != ticker:
        raise ReconstructionInputError(f"Artifact ticker does not match configured ticker {ticker}.")
    supplementary_sha: str | None = None
    supplementary_path_value = artifact_config.get("supplementary_manifest_path")
    supplementary_sha_value = artifact_config.get("supplementary_manifest_sha256")
    if bool(supplementary_path_value) != bool(supplementary_sha_value):
        raise ReconstructionInputError(
            f"Supplementary manifest path and checksum must be supplied together for {ticker}/{model_id}."
        )
    if supplementary_path_value:
        supplementary_path = Path(supplementary_path_value)
        if not supplementary_path.is_absolute():
            supplementary_path = root / supplementary_path
        supplementary_sha = str(supplementary_sha_value).lower()
        if not re.fullmatch(r"[0-9a-f]{64}", supplementary_sha):
            raise ReconstructionInputError(f"Supplementary manifest checksum is invalid for {ticker}/{model_id}.")
        try:
            supplementary_bytes = supplementary_path.read_bytes()
        except OSError as error:
            raise ReconstructionInputError(
                f"Supplementary manifest is missing or unreadable for {ticker}/{model_id}."
            ) from error
        if hashlib.sha256(supplementary_bytes).hexdigest() != supplementary_sha:
            raise ReconstructionInputError(f"Supplementary manifest checksum mismatch for {ticker}/{model_id}.")
        try:
            supplementary = json.loads(supplementary_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ReconstructionInputError(
                f"Supplementary manifest is malformed for {ticker}/{model_id}."
            ) from error
        if not isinstance(supplementary, dict):
            raise ReconstructionInputError(f"Supplementary manifest must be an object for {ticker}/{model_id}.")
        bindings = {
            "ticker": ticker,
            "source_manifest_sha256": expected_manifest_sha,
            "frozen_artifact_sha256": manifest.get("frozen_artifact_sha256"),
            "snapshot_id": manifest.get("snapshot_id"),
            "exclusive_outcome_cutoff": manifest.get("exclusive_outcome_cutoff"),
            "latest_training_target": manifest.get("latest_training_target"),
            "training_rows": manifest.get("training_rows"),
        }
        for key, expected_value in bindings.items():
            actual_value = supplementary.get(key)
            if key == "ticker":
                matches = str(actual_value).upper() == str(expected_value).upper()
            elif key == "training_rows":
                try:
                    matches = int(actual_value) == int(expected_value)
                except (TypeError, ValueError):
                    matches = False
            else:
                matches = str(actual_value) == str(expected_value)
            if not matches:
                raise ReconstructionInputError(
                    f"Supplementary manifest {key} does not bind to the original artifact manifest for {ticker}/{model_id}."
                )
        for key in ("component_model_ids", "component_versions"):
            additions = supplementary.get(key)
            if not isinstance(additions, dict):
                raise ReconstructionInputError(f"Supplementary manifest {key} is missing for {ticker}/{model_id}.")
            existing = manifest.get(key)
            if existing is not None and existing != additions:
                raise ReconstructionInputError(f"Supplementary manifest {key} conflicts with the original manifest.")
            manifest[key] = additions
        additions = supplementary.get("environment")
        if not isinstance(additions, dict):
            raise ReconstructionInputError(f"Supplementary manifest environment is missing for {ticker}/{model_id}.")
        environment = manifest.setdefault("environment", {})
        if not isinstance(environment, dict) or any(
            key in environment and str(environment[key]) != str(value) for key, value in additions.items()
        ):
            raise ReconstructionInputError(f"Supplementary manifest environment conflicts with original metadata.")
        environment.update(additions)
        if supplementary.get("source_revision"):
            if manifest.get("source_revision") and manifest["source_revision"] != supplementary["source_revision"]:
                raise ReconstructionInputError(f"Supplementary manifest source revision conflicts with original metadata.")
            manifest["source_revision"] = supplementary["source_revision"]
    _verify_artifact_environment(manifest, ticker, model_id)
    try:
        artifact_bytes = artifact_path.read_bytes()
    except OSError as error:
        raise ReconstructionInputError(f"Frozen model artifact is missing or unreadable for {ticker}/{model_id}.") from error
    observed_sha = hashlib.sha256(artifact_bytes).hexdigest()
    manifest_sha = str(manifest.get("frozen_artifact_sha256", "")).lower()
    if observed_sha != expected_sha or manifest_sha != expected_sha:
        raise ReconstructionInputError(f"Frozen model artifact checksum mismatch for {ticker}/{model_id}.")

    # Deserialize only after both the externally configured and manifest hashes match.
    try:
        frozen = pickle.loads(artifact_bytes)
    except Exception as error:
        raise ReconstructionInputError(f"Frozen model artifact cannot be loaded for {ticker}/{model_id}.") from error
    if not isinstance(frozen, dict):
        raise ReconstructionInputError(f"Frozen model artifact is malformed for {ticker}/{model_id}.")
    declared, model = _component(manifest, frozen, component_name)
    declared_spec = declared.get("specification")
    model_spec = model.get("specification")
    if not isinstance(declared_spec, dict) or not isinstance(model_spec, dict):
        raise ReconstructionInputError(f"Model specification is missing for {ticker}/{model_id}.")
    family = str(model_spec.get("family", ""))
    if family != expected_family or str(declared_spec.get("family", "")) != expected_family:
        raise ReconstructionInputError(f"Model family mismatch for {ticker}/{model_id}.")
    if tuple(model.get("columns", ())) != tuple(declared.get("columns", ())):
        raise ReconstructionInputError(f"Model feature columns mismatch for {ticker}/{model_id}.")
    if json.dumps(model_spec, sort_keys=True, default=list) != json.dumps(declared_spec, sort_keys=True, default=list):
        raise ReconstructionInputError(f"Model specification mismatch for {ticker}/{model_id}.")
    if str(model.get("calibration")) != str(declared.get("calibration")):
        raise ReconstructionInputError(f"Model calibration mismatch for {ticker}/{model_id}.")
    try:
        artifact_threshold = float(model["threshold"])
        declared_threshold = float(declared["threshold"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReconstructionInputError(f"Artifact threshold is missing for {ticker}/{model_id}.") from error
    if artifact_threshold != declared_threshold or artifact_threshold != threshold:
        raise ReconstructionInputError(f"Approved threshold does not match the artifact for {ticker}/{model_id}.")
    try:
        cutoff = _date(manifest["exclusive_outcome_cutoff"], "exclusive_outcome_cutoff")
        latest_target = _date(manifest["latest_training_target"], "latest_training_target")
    except KeyError as error:
        raise ReconstructionInputError(f"Artifact training cutoff metadata is missing for {ticker}/{model_id}.") from error
    if latest_target >= cutoff:
        raise ReconstructionInputError(f"Artifact training outcome reaches its exclusive cutoff for {ticker}/{model_id}.")
    try:
        component_model_id = str(manifest["component_model_ids"][component_name]).strip()
        configured_model_id = str(artifact_config["model_id"]).strip()
        component_versions = manifest["component_versions"]
        manifest_version = str(component_versions[component_name]).strip()
        configured_artifact_version = str(artifact_config["version"]).strip()
        manifest_training_rows = int(manifest["training_rows"])
        frozen_training_rows = int(frozen["training_rows"])
        frozen_latest_target = _date(frozen["latest_training_target"], "frozen latest_training_target")
    except (KeyError, TypeError, ValueError) as error:
        raise ReconstructionInputError(
            f"Artifact component identity, version, or final-fit provenance metadata is missing for {ticker}/{model_id}."
        ) from error
    if component_model_id != model_id or configured_model_id != model_id:
        raise ReconstructionInputError(f"Artifact model identifier mismatch for {ticker}/{model_id}.")
    if not manifest_version or manifest_version != str(version) or configured_artifact_version != str(version):
        raise ReconstructionInputError(f"Artifact version mismatch for {ticker}/{model_id}.")
    if manifest_training_rows <= 0 or frozen_training_rows != manifest_training_rows:
        raise ReconstructionInputError(f"Artifact training row count mismatch for {ticker}/{model_id}.")
    if frozen_latest_target != latest_target:
        raise ReconstructionInputError(f"Artifact latest training target mismatch for {ticker}/{model_id}.")
    # The manifest's outer validation folds are evidence that model selection
    # did not score outcomes at or after the exclusive training cutoff.
    folds = manifest.get("outer_folds")
    if not isinstance(folds, list) or not folds:
        raise ReconstructionInputError(f"Artifact validation fold cutoff evidence is missing for {ticker}/{model_id}.")
    for fold in folds:
        if not isinstance(fold, dict):
            raise ReconstructionInputError(f"Artifact validation fold metadata is malformed for {ticker}/{model_id}.")
        try:
            fold_start = _date(fold["start"], "validation fold start")
            fold_end = _date(fold["end"], "validation fold end")
        except KeyError as error:
            raise ReconstructionInputError(
                f"Artifact validation fold dates are missing for {ticker}/{model_id}."
            ) from error
        if fold_start > fold_end or fold_end >= cutoff:
            raise ReconstructionInputError(
                f"Artifact validation fold reaches or passes its exclusive outcome cutoff for {ticker}/{model_id}."
            )
    training_snapshot = str(manifest.get("snapshot_id", "")).strip()
    if not training_snapshot:
        raise ReconstructionInputError(f"Artifact training snapshot ID is missing for {ticker}/{model_id}.")
    if not callable(getattr(model.get("estimator"), "predict_proba", None)):
        raise ReconstructionInputError(f"Artifact estimator cannot produce probabilities for {ticker}/{model_id}.")
    return FrozenModelArtifact(
        ticker=ticker,
        model_id=str(model_id),
        version=str(version),
        component=component_name,
        family=family,
        threshold=threshold,
        training_cutoff=cutoff,
        latest_training_target=latest_target,
        training_snapshot_id=training_snapshot,
        artifact_sha256=observed_sha,
        manifest_sha256=expected_manifest_sha,
        supplementary_manifest_sha256=supplementary_sha,
        model=model,
        manifest=manifest,
    )


def _read_config(path: Path) -> dict[str, Any]:
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReconstructionInputError("Reconstruction configuration is missing, unreadable, or invalid JSON.") from error
    if not isinstance(values, dict):
        raise ReconstructionInputError("Reconstruction configuration must be a JSON object.")
    return values


def _source_dates(config: dict[str, Any]) -> tuple[date, ...]:
    period = config["expected_periods_by_source"][RECONSTRUCTION_SOURCE]
    reference = datetime.fromisoformat(config["final_run_reference_at"])
    if config["evaluation_kind"] == "official":
        dates = evaluation._last21_completed_sessions(reference)
        if (period["start_date"] != dates[0].isoformat()
                or period["end_date"] != dates[-1].isoformat()
                or int(period["session_count"]) != 21):
            raise ReconstructionInputError(
                "Historical period does not match the 21 completed XNYS sessions before final_run_reference_at."
            )
        return dates
    start = _date(period["start_date"], "historical start_date")
    end = _date(period["end_date"], "historical end_date")
    days = tuple(sessions(start, end).index)
    if len(days) != int(period["session_count"]):
        raise ReconstructionInputError("Configured historical session_count does not match XNYS sessions.")
    return days


def _configured_artifacts(config: dict[str, Any], config_directory: Path) -> dict[str, dict[str, FrozenModelArtifact]]:
    tickers = tuple(str(value).upper() for value in config["allocations"])
    model_ids = (str(config["primary_model"]), str(config["comparison_model"]))
    versions = config.get("model_versions_by_ticker")
    thresholds = config.get("model_thresholds", {})
    artifact_entries = config.get(MODEL_ARTIFACTS_FIELD)
    if not isinstance(versions, dict):
        raise ReconstructionInputError("Reconstruction requires model_versions_by_ticker for every ticker/model pair.")
    if not isinstance(artifact_entries, dict):
        raise ReconstructionInputError(f"Configuration requires {MODEL_ARTIFACTS_FIELD}.")
    result: dict[str, dict[str, FrozenModelArtifact]] = {}
    for ticker in tickers:
        ticker_versions = versions.get(ticker)
        ticker_thresholds = thresholds.get(ticker)
        ticker_artifacts = artifact_entries.get(ticker)
        if not all(isinstance(value, dict) for value in (ticker_versions, ticker_thresholds, ticker_artifacts)):
            raise ReconstructionInputError(f"Missing version, threshold, or artifact map for {ticker}.")
        if set(ticker_versions) != set(model_ids) or set(ticker_thresholds) != set(model_ids) or set(ticker_artifacts) != set(model_ids):
            raise ReconstructionInputError(f"Ticker {ticker} must configure only both exact model identifiers.")
        result[ticker] = {}
        for model_id in model_ids:
            if model_id not in ticker_versions or model_id not in ticker_thresholds or model_id not in ticker_artifacts:
                raise ReconstructionInputError(f"Missing exact artifact metadata for {ticker}/{model_id}.")
            if not isinstance(ticker_artifacts[model_id], dict):
                raise ReconstructionInputError(f"Artifact metadata must be an object for {ticker}/{model_id}.")
            if ticker_artifacts[model_id].get("approved") is not True:
                raise ReconstructionInputError(f"Artifact approval is unresolved for {ticker}/{model_id}.")
            result[ticker][model_id] = load_model_artifact(
                config_directory,
                ticker,
                model_id,
                ticker_artifacts[model_id],
                version=str(ticker_versions[model_id]),
                approved_threshold=ticker_thresholds[model_id],
            )
    return result


def _final_snapshot(connection, ticker: str, config: dict[str, Any], start: date, end: date
                    ) -> MarketSnapshot:
    as_of = datetime.fromisoformat(config["snapshot_as_of"])
    schedule = sessions(start, end)
    available = tuple(completed_sessions(schedule, as_of).index)
    return _snapshot(connection, ticker, (ticker, MARKET_PROXY), available, start, end, as_of, None)


def _origin_features(connection, ticker: str, origin: date, target: date,
                     snapshot_start: date, feature_schedule: pd.DataFrame
                     ) -> tuple[pd.DataFrame, MarketSnapshot]:
    """Build one feature row from only sessions published by this origin."""
    adjacent = sessions(origin, target)
    if tuple(adjacent.index) != (origin, target):
        raise ReconstructionInputError(f"{ticker} target {target} is not the next XNYS session after {origin}.")
    origin_available = sessions(origin, origin).loc[origin, "available_at"].to_pydatetime()
    causal_schedule = sessions(snapshot_start, origin)
    allowed = tuple(completed_sessions(causal_schedule, origin_available).index)
    snapshot = _snapshot(
        connection, ticker, (ticker, MARKET_PROXY), allowed, snapshot_start, origin,
        origin_available, None,
    )
    feature_frame = build_optimization_features(snapshot, feature_schedule)
    if origin not in feature_frame.index or not bool(feature_frame.loc[origin, "features_ready"]):
        raise ReconstructionInputError(f"Required causal features are unavailable for {ticker} origin {origin}.")
    return feature_frame.loc[[origin]].copy(), snapshot


def _outcome_map(snapshot: MarketSnapshot) -> dict[tuple[date, date], bool]:
    frame = build_features(snapshot, sessions(snapshot.start, snapshot.end))
    result = {}
    for origin, row in frame.iterrows():
        target = row.target_date
        if pd.notna(target) and pd.notna(row.actual_up):
            result[(origin, target)] = bool(row.actual_up)
    return result


def validate_reconstruction_inputs(cache_path: str | Path, config_path: str | Path
                                   ) -> ReconstructionValidationReport:
    """Check cache, exact artifact mappings, cutoff eligibility and feature coverage."""
    cache, config_file = Path(cache_path), Path(config_path)
    errors: list[str] = []
    warnings: list[str] = [
        "Historical market data vintages are unavailable; later corrections to old bars cannot be ruled out."
    ]
    try:
        supplied_config = _read_config(config_file)
        configured_tickers = tuple(str(value).upper() for value in supplied_config.get("allocations", {}))
        configured_models = (str(supplied_config.get("primary_model", "")),
                             str(supplied_config.get("comparison_model", "")))
        supplied_thresholds = supplied_config.get("model_thresholds", {})
        unresolved = [f"{ticker}/{model}" for ticker in configured_tickers for model in configured_models
                      if not isinstance(supplied_thresholds.get(ticker), dict)
                      or supplied_thresholds[ticker].get(model) is None]
        if unresolved:
            return ReconstructionValidationReport(
                False, ("Approved ticker/model thresholds are unresolved: " + ", ".join(unresolved),),
                tuple(warnings), (), 0, 0, 0, None, {}, {}, {}, False, 0,
            )
        # Reuse the evaluation runner's schema, calendar, and official-period rules.
        config = evaluation._load_config(config_file)
    except (ReconstructionInputError, evaluation.EvaluationInputError) as error:
        return ReconstructionValidationReport(False, (str(error),), tuple(warnings), (), 0, 0, 0,
                                              None, {}, {}, {}, False, 0)
    if config.get("official_evaluation_authorized") is True:
        errors.append("Reconstruction configuration must keep official_evaluation_authorized false.")
    if config.get("snapshot_approved") is not True:
        errors.append("The market snapshot is not marked approved by Tiffany/Janelle.")
    if config.get("snapshot_metadata_status") != "verified":
        errors.append("Snapshot identity and reported metadata have not been verified.")
    try:
        evaluation_days = _source_dates(config)
    except (KeyError, TypeError, ValueError, evaluation.EvaluationInputError) as error:
        return ReconstructionValidationReport(False, (str(error),), tuple(warnings), (), 0, 0, 0,
                                              None, {}, {}, {}, False, 0)
    try:
        final_reference = datetime.fromisoformat(config["final_run_reference_at"])
        snapshot_as_of = datetime.fromisoformat(config["snapshot_as_of"])
        data_cutoff = datetime.fromisoformat(config["data_cutoff_at"])
        if any(value.utcoffset() is None for value in (final_reference, snapshot_as_of, data_cutoff)):
            raise ValueError("timestamps must include a timezone")
        if snapshot_as_of > final_reference or data_cutoff > final_reference:
            errors.append("snapshot_as_of and data_cutoff_at must not be later than final_run_reference_at.")
        if data_cutoff > snapshot_as_of:
            errors.append("data_cutoff_at must not be later than snapshot_as_of.")
        start = _date(config["snapshot_start"], "snapshot_start")
        end = _date(config["snapshot_end"], "snapshot_end")
        if end < evaluation_days[-1] or start >= evaluation_days[0]:
            errors.append("Snapshot range must include evaluation outcomes and preceding feature history.")
    except (KeyError, TypeError, ValueError) as error:
        return ReconstructionValidationReport(False, (f"Invalid reconstruction cutoff metadata: {error}",),
                                              tuple(warnings), tuple(map(str, evaluation_days)), 0, 0, 0,
                                              None, {}, {}, {}, False, 0)

    artifacts: dict[str, dict[str, FrozenModelArtifact]] = {}
    try:
        artifacts = _configured_artifacts(config, config_file.parent)
        for ticker, models in artifacts.items():
            for model_id, artifact in models.items():
                if not artifact.manifest.get("source_revision"):
                    warnings.append(
                        f"Artifact source revision is unavailable for {ticker}/{model_id}; verify it with the artifact owner."
                    )
    except (ReconstructionInputError, OSError, TypeError, ValueError) as error:
        errors.append(str(error))

    for ticker, models in artifacts.items():
        first_origin = _previous_session(evaluation_days[0], start)
        for model in models.values():
            if model.training_cutoff > first_origin:
                errors.append(f"Artifact cutoff is after first prediction origin for {ticker}/{model.model_id}.")
    try:
        cache_sha = _sha256(cache)
    except OSError as error:
        cache_sha = None
        errors.append(f"Market cache is missing or unreadable: {error}")
    if cache_sha is not None and cache_sha.lower() != str(config["approved_cache_sha256"]).lower():
        errors.append("Market cache SHA-256 does not match approved_cache_sha256.")

    tickers = tuple(str(value).upper() for value in config["allocations"])
    snapshot_ids: dict[str, str] = {}
    feature_ready: set[tuple[str, date]] = set()
    missing_outcomes = 0
    if cache_sha is not None:
        try:
            with closing(evaluation._read_only_connection(cache)) as connection:
                evaluation._validate_cache_schema(connection)
                expected_bar_count = config.get("reported_bars_per_symbol")
                if expected_bar_count is not None:
                    try:
                        expected_bar_count = int(expected_bar_count)
                        for symbol in (*tickers, MARKET_PROXY):
                            count = connection.execute(
                                "SELECT count(*) FROM bars WHERE symbol=? AND session BETWEEN ? AND ?",
                                (symbol, start.isoformat(), end.isoformat()),
                            ).fetchone()[0]
                            if count != expected_bar_count:
                                errors.append(
                                    f"Reported bar count mismatch for {symbol}: expected {expected_bar_count}, observed {count}."
                                )
                    except (TypeError, ValueError, sqlite3.Error) as error:
                        errors.append(f"Cannot verify reported bar counts: {error}")
                for ticker in tickers:
                    try:
                        snapshot = _final_snapshot(connection, ticker, config, start, end)
                        snapshot_ids[ticker] = snapshot.snapshot_id
                        if config.get("expected_snapshot_ids", {}).get(ticker) != snapshot.snapshot_id:
                            errors.append(f"Evaluation snapshot ID mismatch for {ticker}.")
                        for day in evaluation_days:
                            if day in snapshot.missing_sessions.get(ticker, ()) or day in snapshot.missing_sessions.get(MARKET_PROXY, ()):
                                errors.append(f"Missing stock or SPY bar for {ticker} on evaluation session {day}.")
                        outcome_map = _outcome_map(snapshot)
                        feature_schedule = sessions(start, end)
                        for target in evaluation_days:
                            origin = _previous_session(target, start)
                            try:
                                _frame, _origin_snapshot = _origin_features(
                                    connection, ticker, origin, target, start, feature_schedule,
                                )
                                feature_ready.add((ticker, target))
                            except (ReconstructionInputError, ValueError) as error:
                                errors.append(str(error))
                            if (origin, target) not in outcome_map:
                                missing_outcomes += 1
                    except Exception as error:
                        errors.append(f"Cannot validate {ticker}/SPY cache snapshot: {error}")
        except Exception as error:
            errors.append(f"Market cache validation failed: {error}")
    if missing_outcomes:
        errors.append(f"{missing_outcomes} stock/session outcomes cannot be derived from the cache.")

    expected = len(tickers) * len(evaluation_days) * 2
    supplied_feature_rows = len(feature_ready) * 2
    missing_predictions = expected - supplied_feature_rows
    if missing_predictions:
        errors.append(f"Causal feature coverage is incomplete by {missing_predictions} prediction slot(s).")
    configured_ids = set(config.get("expected_snapshot_ids", {}))
    if configured_ids and configured_ids != set(tickers):
        errors.append("expected_snapshot_ids must cover the configured five stock tickers exactly.")
    versions = config.get("model_versions_by_ticker", {})
    thresholds = config.get("model_thresholds", {})
    return ReconstructionValidationReport(
        ready=not errors,
        errors=tuple(dict.fromkeys(errors)),
        warnings=tuple(dict.fromkeys(warnings)),
        evaluation_sessions=tuple(day.isoformat() for day in evaluation_days),
        expected_prediction_count=expected,
        feature_ready_slots=supplied_feature_rows,
        missing_prediction_count=missing_predictions,
        cache_sha256=cache_sha,
        snapshot_ids=snapshot_ids,
        model_versions_by_ticker={ticker: dict(values) for ticker, values in versions.items()},
        thresholds_by_ticker={ticker: dict(values) for ticker, values in thresholds.items()},
        outcome_vintages_available=False,
        outcome_missing_count=missing_outcomes,
    )


def _previous_session(target: date, start: date) -> date:
    schedule = sessions(start - pd.Timedelta(days=10), target)
    positions = schedule.index.get_indexer([target])
    if positions[0] <= 0:
        raise ReconstructionInputError(f"No preceding XNYS origin session is available for target {target}.")
    return schedule.index[positions[0] - 1]


def reconstruct_predictions(cache_path: str | Path, config_path: str | Path
                            ) -> ReconstructionResult:
    """Build historical prediction rows after every validation check passes."""
    cache, config_file = Path(cache_path), Path(config_path)
    report = validate_reconstruction_inputs(cache, config_file)
    if not report.ready:
        raise ReconstructionInputError("Reconstruction inputs are not ready: " + "; ".join(report.errors))
    config = evaluation._load_config(config_file)
    artifacts = _configured_artifacts(config, config_file.parent)
    start, end = _date(config["snapshot_start"], "snapshot_start"), _date(config["snapshot_end"], "snapshot_end")
    evaluation_days = tuple(date.fromisoformat(value) for value in report.evaluation_sessions)
    feature_schedule = sessions(start, end)
    records: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []
    with closing(evaluation._read_only_connection(cache)) as connection:
        for ticker, ticker_models in artifacts.items():
            for target in evaluation_days:
                origin = _previous_session(target, start)
                try:
                    origin_frame, origin_snapshot = _origin_features(
                        connection, ticker, origin, target, start, feature_schedule,
                    )
                except (ReconstructionInputError, ValueError) as error:
                    exclusions.append({"ticker": ticker, "origin_date": origin, "target_date": target,
                                       "reason": str(error), "source_type": RECONSTRUCTION_SOURCE})
                    continue
                for model_id, artifact in ticker_models.items():
                    scoring_bundle = {"champion": (artifact.model,), "baseline": artifact.model}
                    scored = score_frozen(scoring_bundle, origin_frame)
                    output_name = "champion" if artifact.component.startswith("champion[") else "phase3_forest"
                    row = scored.loc[scored.model.eq(output_name)].iloc[0]
                    records.append({
                        "ticker": ticker,
                        "origin_date": origin.isoformat(),
                        "target_date": target.isoformat(),
                        "model": model_id,
                        "predicted_up": bool(row.predicted_up),
                        "probability_up": float(row.probability_up),
                        "threshold": artifact.threshold,
                        "source_type": RECONSTRUCTION_SOURCE,
                        "issued_at": "",
                        "fit_cutoff": artifact.training_cutoff.isoformat(),
                        "selection_cutoff": artifact.training_cutoff.isoformat(),
                        "snapshot_id": report.snapshot_ids[ticker],
                        "evaluation_snapshot_id": report.snapshot_ids[ticker],
                        "data_snapshot_reference": config["data_snapshot_reference"],
                        "model_version": artifact.version,
                        "policy": str(artifact.manifest.get("policy", "")),
                        "artifact_created_at": str(artifact.manifest.get("frozen_at_utc", "")),
                        "artifact_source_revision": str(artifact.manifest.get("source_revision", "")),
                        "artifact_sha256": artifact.artifact_sha256,
                        "artifact_manifest_sha256": artifact.manifest_sha256,
                        "supplementary_manifest_sha256": artifact.supplementary_manifest_sha256 or "",
                        "training_snapshot_id": artifact.training_snapshot_id,
                        "origin_feature_snapshot_id": origin_snapshot.snapshot_id,
                    })
        # Attach outcome labels only after every prediction call has been produced.
        for ticker in artifacts:
            final_snapshot = _final_snapshot(connection, ticker, config, start, end)
            outcomes = _outcome_map(final_snapshot)
            for row in records:
                if row["ticker"] != ticker:
                    continue
                outcome = outcomes.get((date.fromisoformat(row["origin_date"]),
                                        date.fromisoformat(row["target_date"])))
                if outcome is None:
                    raise ReconstructionInputError(
                        f"Actual outcome is unavailable for {ticker} {row['target_date']}."
                    )
                row["actual_up"] = bool(outcome)
    predictions = pd.DataFrame(records)
    if not predictions.empty and predictions.duplicated(
        ["ticker", "origin_date", "target_date", "model", "source_type"], keep=False,
    ).any():
        raise ReconstructionInputError("Reconstruction produced duplicate ticker/model/session records.")
    if len(predictions) != report.expected_prediction_count:
        raise ReconstructionInputError(
            f"Reconstruction produced {len(predictions)} of {report.expected_prediction_count} expected prediction records."
        )
    manifest = {
        "evaluation_kind": config["evaluation_kind"],
        "run_id": config["run_id"],
        "data_snapshot_reference": config["data_snapshot_reference"],
        "cache_sha256": report.cache_sha256,
        "evaluation_snapshot_ids": report.snapshot_ids,
        "final_run_reference_at": config.get("final_run_reference_at"),
        "evaluation_sessions": report.evaluation_sessions,
        "prediction_source": RECONSTRUCTION_SOURCE,
        "prediction_count": len(predictions),
        "model_versions_by_ticker": report.model_versions_by_ticker,
        "thresholds_by_ticker": report.thresholds_by_ticker,
        "artifacts_by_ticker": {
            ticker: {
                model_id: {
                    "component": artifact.component,
                    "family": artifact.family,
                    "version": artifact.version,
                    "model_id": artifact.model_id,
                    "sha256": artifact.artifact_sha256,
                    "manifest_sha256": artifact.manifest_sha256,
                    "supplementary_manifest_sha256": artifact.supplementary_manifest_sha256,
                    "training_cutoff_exclusive": artifact.training_cutoff.isoformat(),
                    "latest_training_target": artifact.latest_training_target.isoformat(),
                    "training_snapshot_id": artifact.training_snapshot_id,
                    "artifact_created_at": artifact.manifest.get("frozen_at_utc"),
                    "source_revision": artifact.manifest.get("source_revision"),
                    "policy": artifact.manifest.get("policy"),
                }
                for model_id, artifact in models.items()
            }
            for ticker, models in artifacts.items()
        },
        "historical_data_vintages_available": False,
        "source_revision": _source_revision(),
    }
    return ReconstructionResult(predictions, pd.DataFrame(exclusions), report, manifest)


def _source_revision() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def write_reconstruction_outputs(result: ReconstructionResult, output_dir: str | Path) -> Path:
    """Write prediction and provenance files without overwriting prior output."""
    output = Path(output_dir)
    if output.exists():
        raise ReconstructionInputError(f"Output directory already exists; refusing to overwrite: {output}")
    output.mkdir(parents=True, exist_ok=False)
    prediction_path = output / "prediction_records.csv"
    exclusions_path = output / "reconstruction_exclusions.csv"
    manifest_path = output / "reconstruction_manifest.json"
    result.predictions.to_csv(prediction_path, index=False)
    result.exclusions.to_csv(exclusions_path, index=False)
    manifest = dict(result.manifest)
    manifest["output_sha256"] = {
        "prediction_records.csv": _sha256(prediction_path),
        "reconstruction_exclusions.csv": _sha256(exclusions_path),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    return output
