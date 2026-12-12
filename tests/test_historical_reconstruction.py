from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
from importlib import metadata as package_metadata
import json
import pickle
import sqlite3

import numpy as np
import pytest
import pandas as pd

from quantsight import reconstruction
from quantsight.data import _snapshot
from quantsight.sessions import completed_sessions, sessions
from scripts import backtesting_evaluation as evaluation_runner
from scripts import historical_reconstruction as reconstruction_cli


class SyntheticEstimator:
    def predict_proba(self, matrix):
        return np.tile([0.4, 0.6], (len(matrix), 1))


def _write_artifact(tmp_path, *, ticker="AAPL", family="logistic", threshold=0.55):
    artifact_dir = tmp_path / ticker
    artifact_dir.mkdir()
    artifact_path = artifact_dir / "frozen-models.pkl"
    model = {
        "estimator": SyntheticEstimator(),
        "columns": ("rsi_14",),
        "calibrator": None,
        "calibration": "raw",
        "threshold": threshold,
    }
    frozen = {
        "winner": "logistic",
        "champion": (model,),
        "baseline": {
            **model,
            "specification": {"family": "forest", "feature_set": "technical", "parameters": (6, 10)},
            "threshold": 0.50,
        },
        "training_rows": 1000,
        "latest_training_target": date(2025, 10, 30),
    }
    frozen["champion"] = ({
        **model,
        "specification": {"family": family, "feature_set": "relative_volume", "parameters": (1.0,),
                          "class_weight": "balanced"},
        "threshold": threshold,
    },)
    artifact_path.write_bytes(pickle.dumps(frozen))
    checksum = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    manifest = {
        "policy": "synthetic-optimization-policy",
        "ticker": ticker,
        "component_model_ids": {"champion[0]": "approved-logistic-v1", "baseline": "approved-forest-v1"},
        "component_versions": {
            "champion[0]": f"{ticker}-logistic-artifact-v1",
            "baseline": f"{ticker}-forest-artifact-v1",
        },
        "snapshot_id": f"synthetic-training-{ticker}",
        "exclusive_outcome_cutoff": "2025-10-31",
        "latest_training_target": "2025-10-30",
        "training_rows": 1000,
        "environment": {
            "python": __import__("sys").version.split()[0],
            "pandas": package_metadata.version("pandas"),
            "numpy": package_metadata.version("numpy"),
            "scipy": package_metadata.version("scipy"),
            "scikit_learn": package_metadata.version("scikit-learn"),
        },
        "outer_folds": [{"start": "2025-01-02", "end": "2025-04-02"},
                        {"start": "2025-04-03", "end": "2025-07-02"},
                        {"start": "2025-07-03", "end": "2025-10-30"}],
        "frozen_artifact_sha256": checksum,
        "winner": "logistic",
        "champion": [{
            "specification": frozen["champion"][0]["specification"],
            "columns": ["rsi_14"],
            "calibration": "raw",
            "threshold": threshold,
        }],
        "baseline": {
            "specification": frozen["baseline"]["specification"],
            "columns": ["rsi_14"],
            "calibration": "raw",
            "threshold": 0.50,
        },
    }
    manifest_path = artifact_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_checksum = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    return manifest_path, artifact_path, checksum, manifest_checksum


def test_load_artifact_checks_manifest_model_version_and_threshold(tmp_path):
    manifest_path, artifact_path, checksum, manifest_checksum = _write_artifact(tmp_path)

    loaded = reconstruction.load_model_artifact(
        tmp_path,
        "AAPL",
        "approved-logistic-v1",
        {
            "manifest_path": str(manifest_path.relative_to(tmp_path)),
            "manifest_sha256": manifest_checksum,
            "artifact_path": str(artifact_path.relative_to(tmp_path)),
            "sha256": checksum,
            "component": "champion[0]",
            "family": "logistic",
            "model_id": "approved-logistic-v1",
            "version": "AAPL-logistic-artifact-v1",
        },
        version="AAPL-logistic-artifact-v1",
        approved_threshold=0.55,
    )

    assert loaded.ticker == "AAPL"
    assert loaded.model_id == "approved-logistic-v1"
    assert loaded.version == "AAPL-logistic-artifact-v1"
    assert loaded.training_cutoff == date(2025, 10, 31)
    assert loaded.latest_training_target == date(2025, 10, 30)
    assert loaded.threshold == pytest.approx(0.55)
    assert loaded.model["specification"]["family"] == "logistic"


def test_janelle_manifest_aliases_nested_validation_and_ticker_model_metadata_load(tmp_path):
    manifest_path, artifact_path, artifact_sha, _ = _write_artifact(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.pop("exclusive_outcome_cutoff")
    manifest["exclusive_training_cutoff"] = "2025-10-31"
    manifest.pop("component_model_ids")
    manifest.pop("component_versions")
    manifest.pop("outer_folds")
    manifest["validation_evidence"] = {
        "scheme": "chronological",
        "outer_folds": [
            {"validation": {"start_date": "2025-01-02", "end_date": "2025-04-02"}},
            {"validation": {"start_date": "2025-04-03", "end_date": "2025-07-02"}},
            {"validation": {"start_date": "2025-07-03", "end_date": "2025-10-30"}},
        ],
    }
    manifest["model_metadata"] = {
        "AAPL": {
            "champion[0]": {
                "model_id": "approved-logistic-v1",
                "version": "AAPL-logistic-artifact-v1",
                "artifact_reference": "frozen-models.pkl",
                "artifact_sha256": artifact_sha,
                "family": "logistic",
                "threshold": 0.55,
            },
            "baseline": {
                "model_identifier": "approved-forest-v1",
                "model_version": "AAPL-forest-artifact-v1",
                "artifact_reference": {"path": "frozen-models.pkl", "sha256": artifact_sha},
                "family": "forest",
                "threshold": 0.50,
            },
        },
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    loaded = reconstruction.load_model_artifact(
        tmp_path,
        "AAPL",
        "approved-logistic-v1",
        {
            "manifest_path": str(manifest_path.relative_to(tmp_path)),
            "manifest_sha256": manifest_sha,
            "artifact_reference": str(artifact_path.relative_to(tmp_path)),
            "sha256": artifact_sha,
            "component": "champion[0]",
            "family": "logistic",
            "model_id": "approved-logistic-v1",
            "version": "AAPL-logistic-artifact-v1",
        },
        version="AAPL-logistic-artifact-v1",
        approved_threshold=0.55,
    )

    assert loaded.training_cutoff == date(2025, 10, 31)
    assert loaded.model_id == "approved-logistic-v1"
    assert loaded.version == "AAPL-logistic-artifact-v1"
    baseline = reconstruction.load_model_artifact(
        tmp_path,
        "AAPL",
        "approved-forest-v1",
        {
            "manifest_path": str(manifest_path.relative_to(tmp_path)),
            "manifest_sha256": manifest_sha,
            "artifact_reference": str(artifact_path.relative_to(tmp_path)),
            "sha256": artifact_sha,
            "component": "baseline",
            "family": "forest",
            "model_id": "approved-forest-v1",
            "version": "AAPL-forest-artifact-v1",
        },
        version="AAPL-forest-artifact-v1",
        approved_threshold=0.50,
    )
    assert baseline.family == "forest"
    assert baseline.threshold == pytest.approx(0.50)


def test_janelle_list_model_metadata_and_per_model_chronological_folds_load(tmp_path):
    manifest_path, artifact_path, artifact_sha, _ = _write_artifact(tmp_path, ticker="MSFT")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.pop("outer_folds")
    manifest["model_metadata"] = [
        {
            "model_identifier": "approved-logistic-v1",
            "role": "champion",
            "family": "logistic",
            "threshold": 0.55,
            "validation_evidence": {
                "method": "chronological expanding-window out-of-fold validation",
                "folds": [
                    {"validation_target_start": "2025-01-02", "validation_target_end": "2025-04-02"},
                    {"validation_target_start": "2025-04-03", "validation_target_end": "2025-07-02"},
                    {"validation_target_start": "2025-07-03", "validation_target_end": "2025-10-30"},
                ],
            },
        },
        {
            "model_identifier": "approved-forest-v1",
            "role": "baseline",
            "family": "forest",
            "threshold": 0.50,
            "validation_evidence": {
                "method": "chronological expanding-window out-of-fold validation",
                "folds": [
                    {"validation_target_start": "2025-01-02", "validation_target_end": "2025-04-02"},
                    {"validation_target_start": "2025-04-03", "validation_target_end": "2025-07-02"},
                    {"validation_target_start": "2025-07-03", "validation_target_end": "2025-10-30"},
                ],
            },
        },
    ]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    loaded = reconstruction.load_model_artifact(
        tmp_path,
        "MSFT",
        "approved-logistic-v1",
        {
            "manifest_path": str(manifest_path.relative_to(tmp_path)),
            "manifest_sha256": manifest_sha,
            "artifact_path": str(artifact_path.relative_to(tmp_path)),
            "sha256": artifact_sha,
            "component": "champion[0]",
            "family": "logistic",
            "model_id": "approved-logistic-v1",
            "version": "MSFT-logistic-artifact-v1",
        },
        version="MSFT-logistic-artifact-v1",
        approved_threshold=0.55,
    )

    assert loaded.model_id == "approved-logistic-v1"
    assert loaded.manifest["model_metadata"][0]["role"] == "champion"


def test_conflicting_exclusive_training_cutoff_aliases_are_rejected():
    with pytest.raises(reconstruction.ReconstructionInputError, match="cutoff fields conflict"):
        reconstruction._normalize_training_cutoff({
            "exclusive_outcome_cutoff": "2025-10-31",
            "exclusive_training_cutoff": "2025-11-01",
        })


def test_nested_validation_evidence_requires_chronological_marker():
    with pytest.raises(reconstruction.ReconstructionInputError, match="explicitly declare chronological"):
        reconstruction._validation_folds({
            "validation_evidence": {"folds": [{"start": "2025-01-01", "end": "2025-01-30"}]},
        })


@pytest.mark.parametrize("approval", ["approved", "wrong_artifact", "wrong_manifest"])
def test_approved_aapl_legacy_exception_reports_missing_metadata_and_runs_frozen_model(
    tmp_path, monkeypatch, approval
):
    manifest_path, artifact_path, artifact_sha, _ = _write_artifact(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["environment"].pop("numpy")
    manifest["environment"].pop("scipy")
    manifest["component_model_ids"].pop("champion[0]")
    manifest["component_versions"].pop("champion[0]")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    assert reconstruction.AAPL_LEGACY_METADATA_EXCEPTION_ENABLED is True
    monkeypatch.setattr(
        reconstruction, "AAPL_APPROVED_ARTIFACT_SHA256",
        artifact_sha if approval != "wrong_artifact" else "0" * 64,
    )
    monkeypatch.setattr(
        reconstruction, "AAPL_APPROVED_MANIFEST_SHA256",
        manifest_sha if approval != "wrong_manifest" else "0" * 64,
    )

    if approval != "approved":
        def forbidden_loads(payload):
            raise AssertionError("Unapproved artifact was unpickled.")

        monkeypatch.setattr(reconstruction.pickle, "loads", forbidden_loads)
        with pytest.raises(
            reconstruction.ReconstructionInputError,
            match="runtime compatibility metadata lacks",
        ):
            reconstruction.load_model_artifact(
                tmp_path,
                "AAPL",
                "approved-logistic-v1",
                {
                    "manifest_path": str(manifest_path.relative_to(tmp_path)),
                    "manifest_sha256": manifest_sha,
                    "artifact_path": str(artifact_path.relative_to(tmp_path)),
                    "sha256": artifact_sha,
                    "component": "champion[0]",
                    "family": "logistic",
                    "model_id": "approved-logistic-v1",
                    "version": "AAPL-logistic-artifact-v1",
                    "enable_aapl_legacy_metadata_exception": True,
                },
                version="AAPL-logistic-artifact-v1",
                approved_threshold=0.55,
            )
        return

    loaded = reconstruction.load_model_artifact(
        tmp_path,
        "AAPL",
        "approved-logistic-v1",
        {
            "manifest_path": str(manifest_path.relative_to(tmp_path)),
            "manifest_sha256": manifest_sha,
            "artifact_path": str(artifact_path.relative_to(tmp_path)),
            "sha256": artifact_sha,
            "component": "champion[0]",
            "family": "logistic",
            "model_id": "approved-logistic-v1",
            "version": "AAPL-logistic-artifact-v1",
            "enable_aapl_legacy_metadata_exception": True,
        },
        version="AAPL-logistic-artifact-v1",
        approved_threshold=0.55,
    )
    assert any("NumPy/SciPy versions are unavailable" in warning for warning in loaded.compatibility_warnings)
    assert any("component model identifier is not independently recorded" in warning
               for warning in loaded.compatibility_warnings)
    scored = reconstruction.score_frozen(
        {"champion": (loaded.model,), "baseline": loaded.model},
        pd.DataFrame([{"features_ready": True, "target_date": date(2026, 11, 10), "rsi_14": 0.25}],
                     index=pd.Index([date(2026, 11, 9)])),
    )
    assert len(scored) == 2
    assert bool(scored.loc[scored.model.eq("champion"), "predicted_up"].iloc[0])


def test_aapl_exception_flag_does_not_weaken_other_tickers(tmp_path):
    manifest_path, artifact_path, artifact_sha, _ = _write_artifact(tmp_path, ticker="MSFT")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["environment"].pop("numpy")
    manifest["environment"].pop("scipy")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    with pytest.raises(reconstruction.ReconstructionInputError, match="runtime compatibility metadata lacks"):
        reconstruction.load_model_artifact(
            tmp_path,
            "MSFT",
            "approved-logistic-v1",
            {
                "manifest_path": str(manifest_path.relative_to(tmp_path)),
                "manifest_sha256": manifest_sha,
                "artifact_path": str(artifact_path.relative_to(tmp_path)),
                "sha256": artifact_sha,
                "component": "champion[0]",
                "family": "logistic",
                "model_id": "approved-logistic-v1",
                "version": "MSFT-logistic-artifact-v1",
                "enable_aapl_legacy_metadata_exception": True,
            },
            version="MSFT-logistic-artifact-v1",
            approved_threshold=0.55,
        )


def test_existing_artifact_accepts_checksum_bound_supplementary_manifest(tmp_path):
    manifest_path, artifact_path, artifact_sha, _ = _write_artifact(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    component_ids = manifest.pop("component_model_ids")
    component_versions = manifest.pop("component_versions")
    manifest["environment"].pop("numpy")
    manifest["environment"].pop("scipy")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    original_manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    supplementary = {
        "ticker": "AAPL",
        "source_manifest_sha256": original_manifest_sha,
        "frozen_artifact_sha256": artifact_sha,
        "snapshot_id": manifest["snapshot_id"],
        "exclusive_outcome_cutoff": manifest["exclusive_outcome_cutoff"],
        "latest_training_target": manifest["latest_training_target"],
        "training_rows": manifest["training_rows"],
        "component_model_ids": component_ids,
        "component_versions": component_versions,
        "environment": {
            "numpy": package_metadata.version("numpy"),
            "scipy": package_metadata.version("scipy"),
        },
    }
    supplementary_path = tmp_path / "approved-supplementary-manifest.json"
    supplementary_path.write_text(json.dumps(supplementary), encoding="utf-8")
    supplementary_sha = hashlib.sha256(supplementary_path.read_bytes()).hexdigest()

    loaded = reconstruction.load_model_artifact(
        tmp_path,
        "AAPL",
        "approved-logistic-v1",
        {
            "manifest_path": str(manifest_path.relative_to(tmp_path)),
            "manifest_sha256": original_manifest_sha,
            "supplementary_manifest_path": str(supplementary_path.relative_to(tmp_path)),
            "supplementary_manifest_sha256": supplementary_sha,
            "artifact_path": str(artifact_path.relative_to(tmp_path)),
            "sha256": artifact_sha,
            "component": "champion[0]",
            "model_id": "approved-logistic-v1",
            "version": "AAPL-logistic-artifact-v1",
            "family": "logistic",
        },
        version="AAPL-logistic-artifact-v1",
        approved_threshold=0.55,
    )

    assert loaded.artifact_sha256 == artifact_sha
    assert loaded.manifest_sha256 == original_manifest_sha
    assert loaded.supplementary_manifest_sha256 == supplementary_sha
    assert loaded.training_snapshot_id == "synthetic-training-AAPL"


def test_supplementary_manifest_must_bind_to_original_manifest(tmp_path):
    manifest_path, artifact_path, artifact_sha, _ = _write_artifact(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    original_manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    supplementary = {
        "ticker": "AAPL",
        "source_manifest_sha256": "0" * 64,
        "frozen_artifact_sha256": artifact_sha,
        "snapshot_id": manifest["snapshot_id"],
        "exclusive_outcome_cutoff": manifest["exclusive_outcome_cutoff"],
        "latest_training_target": manifest["latest_training_target"],
        "training_rows": manifest["training_rows"],
        "component_model_ids": manifest["component_model_ids"],
        "component_versions": manifest["component_versions"],
        "environment": {"numpy": package_metadata.version("numpy"), "scipy": package_metadata.version("scipy")},
    }
    supplementary_path = tmp_path / "invalid-supplementary-manifest.json"
    supplementary_path.write_text(json.dumps(supplementary), encoding="utf-8")
    supplementary_sha = hashlib.sha256(supplementary_path.read_bytes()).hexdigest()

    with pytest.raises(reconstruction.ReconstructionInputError, match="does not bind"):
        reconstruction.load_model_artifact(
            tmp_path,
            "AAPL",
            "approved-logistic-v1",
            {
                "manifest_path": str(manifest_path.relative_to(tmp_path)),
                "manifest_sha256": original_manifest_sha,
                "supplementary_manifest_path": str(supplementary_path.relative_to(tmp_path)),
                "supplementary_manifest_sha256": supplementary_sha,
                "artifact_path": str(artifact_path.relative_to(tmp_path)),
                "sha256": artifact_sha,
                "component": "champion[0]",
                "model_id": "approved-logistic-v1",
                "version": "AAPL-logistic-artifact-v1",
                "family": "logistic",
            },
            version="AAPL-logistic-artifact-v1",
            approved_threshold=0.55,
        )


def test_artifact_checksum_mismatch_fails_before_deserialization(tmp_path, monkeypatch):
    manifest_path, artifact_path, _, manifest_checksum = _write_artifact(tmp_path)
    called = False

    def forbidden_load(_stream):
        nonlocal called
        called = True
        raise AssertionError("mismatched artifact must not be deserialized")

    monkeypatch.setattr(reconstruction.pickle, "loads", forbidden_load)
    with pytest.raises(reconstruction.ReconstructionInputError, match="checksum"):
        reconstruction.load_model_artifact(
            tmp_path,
            "AAPL",
            "approved-logistic-v1",
            {
                "manifest_path": str(manifest_path.relative_to(tmp_path)),
                "manifest_sha256": manifest_checksum,
                "artifact_path": str(artifact_path.relative_to(tmp_path)),
                "sha256": "0" * 64,
                "component": "champion[0]",
                "family": "logistic",
                "model_id": "approved-logistic-v1",
                "version": "AAPL-logistic-artifact-v1",
            },
            version="AAPL-logistic-artifact-v1",
            approved_threshold=0.55,
        )
    assert called is False


def test_manifest_checksum_mismatch_fails_before_deserialization(tmp_path, monkeypatch):
    manifest_path, artifact_path, checksum, manifest_checksum = _write_artifact(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["policy"] = "tampered-policy"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    called = False

    def forbidden_load(_payload):
        nonlocal called
        called = True
        raise AssertionError("mismatched manifest must not load the artifact")

    monkeypatch.setattr(reconstruction.pickle, "loads", forbidden_load)
    with pytest.raises(reconstruction.ReconstructionInputError, match="manifest checksum"):
        reconstruction.load_model_artifact(
            tmp_path,
            "AAPL",
            "approved-logistic-v1",
            {
                "manifest_path": str(manifest_path.relative_to(tmp_path)),
                "manifest_sha256": manifest_checksum,
                "artifact_path": str(artifact_path.relative_to(tmp_path)),
                "sha256": checksum,
                "component": "champion[0]",
                "family": "logistic",
                "model_id": "approved-logistic-v1",
                "version": "AAPL-logistic-artifact-v1",
            },
            version="AAPL-logistic-artifact-v1",
            approved_threshold=0.55,
        )
    assert called is False


def test_runtime_incompatibility_fails_before_deserialization(tmp_path, monkeypatch):
    manifest_path, artifact_path, checksum, _ = _write_artifact(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["environment"]["numpy"] = "0.0.0-incompatible"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_checksum = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    called = False

    def forbidden_load(_payload):
        nonlocal called
        called = True
        raise AssertionError("incompatible artifact must not be deserialized")

    monkeypatch.setattr(reconstruction.pickle, "loads", forbidden_load)
    with pytest.raises(reconstruction.ReconstructionInputError, match="runtime is incompatible"):
        reconstruction.load_model_artifact(
            tmp_path,
            "AAPL",
            "approved-logistic-v1",
            {
                "manifest_path": str(manifest_path.relative_to(tmp_path)),
                "manifest_sha256": manifest_checksum,
                "artifact_path": str(artifact_path.relative_to(tmp_path)),
                "sha256": checksum,
                "component": "champion[0]",
                "family": "logistic",
                "model_id": "approved-logistic-v1",
                "version": "AAPL-logistic-artifact-v1",
            },
            version="AAPL-logistic-artifact-v1",
            approved_threshold=0.55,
        )
    assert called is False


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"ticker": "MSFT"}, "ticker"),
        ({"component": "champion[4]"}, "component"),
        ({"family": "forest"}, "family"),
        ({"model_id": "different-logistic-id"}, "model identifier mismatch"),
        ({"approved_threshold": 0.60}, "threshold"),
        ({"version": ""}, "version"),
        ({"version": "different-artifact-version"}, "version mismatch"),
    ],
)
def test_artifact_identity_and_metadata_mismatches_are_rejected(tmp_path, changes, message):
    manifest_path, artifact_path, checksum, manifest_checksum = _write_artifact(tmp_path)
    entry = {
        "manifest_path": str(manifest_path.relative_to(tmp_path)),
        "manifest_sha256": manifest_checksum,
        "artifact_path": str(artifact_path.relative_to(tmp_path)),
        "sha256": checksum,
        "component": "champion[0]",
        "family": "logistic",
        "model_id": "approved-logistic-v1",
        "version": "AAPL-logistic-artifact-v1",
    }
    ticker = changes.get("ticker", "AAPL")
    version = changes.get("version", "AAPL-logistic-artifact-v1")
    threshold = changes.get("approved_threshold", 0.55)
    for key in ("component", "family", "model_id"):
        if key in changes:
            entry[key] = changes[key]

    with pytest.raises(reconstruction.ReconstructionInputError, match=message):
        reconstruction.load_model_artifact(
            tmp_path,
            ticker,
            "approved-logistic-v1",
            entry,
            version=version,
            approved_threshold=threshold,
        )


def test_missing_threshold_is_not_inferred_from_model_family(tmp_path):
    manifest_path, artifact_path, checksum, manifest_checksum = _write_artifact(tmp_path)
    with pytest.raises(reconstruction.ReconstructionInputError, match="approved threshold"):
        reconstruction.load_model_artifact(
            tmp_path,
            "AAPL",
            "approved-logistic-v1",
            {
                "manifest_path": str(manifest_path.relative_to(tmp_path)),
                "manifest_sha256": manifest_checksum,
                "artifact_path": str(artifact_path.relative_to(tmp_path)),
                "sha256": checksum,
                "component": "champion[0]",
                "family": "logistic",
                "model_id": "approved-logistic-v1",
                "version": "AAPL-logistic-artifact-v1",
            },
            version="AAPL-logistic-artifact-v1",
            approved_threshold=None,
        )


def _write_synthetic_cache(path, *, missing=()):
    first = date(2026, 1, 5)
    schedule = sessions(first, first + timedelta(days=500))
    days = tuple(schedule.index)
    cutoff = schedule.loc[days[-1], "available_at"].to_pydatetime() + timedelta(hours=2)
    with sqlite3.connect(path) as connection:
        connection.executescript("""
            CREATE TABLE bars (
                symbol TEXT NOT NULL, session TEXT NOT NULL,
                open REAL NOT NULL, high REAL NOT NULL, low REAL NOT NULL,
                close REAL NOT NULL, volume INTEGER NOT NULL, fetched_at TEXT NOT NULL,
                PRIMARY KEY (symbol, session)
            );
            CREATE TABLE coverage (
                symbol TEXT NOT NULL, session TEXT NOT NULL, checked_at TEXT NOT NULL,
                PRIMARY KEY (symbol, session)
            );
            CREATE TABLE splits (
                id TEXT PRIMARY KEY, symbol TEXT NOT NULL, session TEXT NOT NULL,
                processed_on TEXT NOT NULL, ratio REAL NOT NULL
            );
        """)
        for ticker, base in (("AAA", 100.0), ("BBB", 60.0), ("SPY", 400.0)):
            for index, day in enumerate(days):
                if (ticker, day) in missing:
                    continue
                close = base + index * 0.2 + (index % 7) * 0.03
                connection.execute(
                    "INSERT INTO bars VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (ticker, day.isoformat(), close - 0.1, close + 0.4, close - 0.5,
                     close, 1000 + index, cutoff.isoformat()),
                )
                connection.execute(
                    "INSERT INTO coverage VALUES (?, ?, ?)",
                    (ticker, day.isoformat(), cutoff.isoformat()),
                )
    return days, cutoff


def _write_synthetic_pair(config_dir, ticker):
    primary_manifest, primary_artifact, primary_sha, _ = _write_artifact(
        config_dir, ticker=ticker, family="logistic", threshold=0.55,
    )
    # Keep the comparison component and its metadata in the same per-ticker bundle.
    manifest = json.loads(primary_manifest.read_text(encoding="utf-8"))
    artifact = pickle.loads(primary_artifact.read_bytes())
    forest = artifact["baseline"]
    manifest["baseline"]["specification"] = forest["specification"]
    manifest["baseline"]["columns"] = ["rsi_14"]
    manifest["baseline"]["calibration"] = "raw"
    manifest["baseline"]["threshold"] = 0.50
    manifest["component_model_ids"] = {
        "champion[0]": "approved-logistic-id",
        "baseline": "approved-forest-id",
    }
    manifest["frozen_artifact_sha256"] = primary_sha
    primary_manifest.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_checksum = hashlib.sha256(primary_manifest.read_bytes()).hexdigest()
    return {
        "approved-logistic-id": {
            "manifest_path": str(primary_manifest.relative_to(config_dir)),
            "manifest_sha256": manifest_checksum,
            "artifact_path": str(primary_artifact.relative_to(config_dir)),
            "sha256": primary_sha,
            "component": "champion[0]",
            "family": "logistic",
            "model_id": "approved-logistic-id",
            "version": f"{ticker}-logistic-artifact-v1",
            "approved": True,
        },
        "approved-forest-id": {
            "manifest_path": str(primary_manifest.relative_to(config_dir)),
            "manifest_sha256": manifest_checksum,
            "artifact_path": str(primary_artifact.relative_to(config_dir)),
            "sha256": primary_sha,
            "component": "baseline",
            "family": "forest",
            "model_id": "approved-forest-id",
            "version": f"{ticker}-forest-artifact-v1",
            "approved": True,
        },
    }


def _synthetic_runner_config(cache_path, config_dir, days, cutoff):
    tickers = ("AAA", "BBB")
    targets = days[280:282]
    snapshot_ids = {}
    window_snapshot_ids = {}
    with sqlite3.connect(cache_path) as connection:
        eligible = tuple(completed_sessions(sessions(days[0], days[-1]), cutoff).index)
        for ticker in tickers:
            snapshot = _snapshot(connection, ticker, (ticker, "SPY"), eligible,
                                 days[0], days[-1], cutoff, None)
            snapshot_ids[ticker] = snapshot.snapshot_id
            window_snapshot = _snapshot(connection, ticker, (ticker, "SPY"), targets,
                                        targets[0], targets[-1], cutoff, None)
            window_snapshot_ids[ticker] = window_snapshot.snapshot_id
    artifact_map = {ticker: _write_synthetic_pair(config_dir, ticker) for ticker in tickers}
    return {
        "evaluation_kind": "synthetic_test",
        "run_id": "synthetic-reconstruction-test",
        "run_label": "SYNTHETIC RECONSTRUCTION TEST - NOT OFFICIAL RESULTS",
        "configuration_version": "synthetic-config-v1",
        "data_snapshot_reference": "synthetic-cache-reference",
        "starting_capital": 2000,
        "allocations": {ticker: 1000 for ticker in tickers},
        "transaction_cost_rate": 0.001,
        "slippage_rate": 0.0,
        "confidence_band": 0.05,
        "primary_model": "approved-logistic-id",
        "comparison_model": "approved-forest-id",
        "model_versions_by_ticker": {
            ticker: {"approved-logistic-id": f"{ticker}-logistic-artifact-v1",
                     "approved-forest-id": f"{ticker}-forest-artifact-v1"}
            for ticker in tickers
        },
        "model_thresholds": {
            ticker: {"approved-logistic-id": 0.55, "approved-forest-id": 0.50}
            for ticker in tickers
        },
        "expected_periods_by_source": {
            "historical_reconstruction": {
                "start_date": targets[0].isoformat(), "end_date": targets[-1].isoformat(),
                "session_count": len(targets),
            }
        },
        "final_run_reference_at": cutoff.isoformat(),
        "snapshot_start": days[0].isoformat(),
        "snapshot_end": days[-1].isoformat(),
        "snapshot_as_of": cutoff.isoformat(),
        "data_cutoff_at": cutoff.isoformat(),
        "approved_cache_sha256": hashlib.sha256(cache_path.read_bytes()).hexdigest(),
        "expected_snapshot_ids": snapshot_ids,
        "expected_evaluation_window_snapshot_ids": window_snapshot_ids,
        "snapshot_metadata_status": "verified",
        "snapshot_approved": True,
        "model_artifacts_by_ticker": artifact_map,
        "official_evaluation_authorized": False,
    }


def _refresh_synthetic_cache_identity(cache_path, config_path):
    config = json.loads(config_path.read_text(encoding="utf-8"))
    start = date.fromisoformat(config["snapshot_start"])
    end = date.fromisoformat(config["snapshot_end"])
    as_of = datetime.fromisoformat(config["snapshot_as_of"])
    schedule = sessions(start, end)
    eligible = tuple(completed_sessions(schedule, as_of).index)
    with sqlite3.connect(cache_path) as connection:
        config["expected_snapshot_ids"] = {
            ticker: _snapshot(connection, ticker, (ticker, "SPY"), eligible,
                              start, end, as_of, None).snapshot_id
            for ticker in config["allocations"]
        }
        window_dates = reconstruction._source_dates(config)
        config["expected_evaluation_window_snapshot_ids"] = {
            ticker: _snapshot(connection, ticker, (ticker, "SPY"), window_dates,
                              window_dates[0], window_dates[-1], as_of, None).snapshot_id
            for ticker in config["allocations"]
        }
    config["approved_cache_sha256"] = hashlib.sha256(cache_path.read_bytes()).hexdigest()
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return config


def test_reconstruction_export_is_point_in_time_and_runner_compatible(tmp_path):
    cache_path = tmp_path / "synthetic.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config["historical_window_status"] = "provisional"
    config["data_retrieved_at"] = (cutoff + timedelta(hours=4)).isoformat()
    expected_sessions = reconstruction._source_dates(config)
    config_path = tmp_path / "synthetic-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")

    validation = reconstruction.validate_reconstruction_inputs(cache_path, config_path)
    assert validation.ready, validation.errors
    assert validation.expected_prediction_count == 8
    assert validation.missing_prediction_count == 0
    assert validation.evaluation_window_snapshot_ids == config["expected_evaluation_window_snapshot_ids"]
    assert any("retrieved after final_run_reference_at" in warning for warning in validation.warnings)

    result = reconstruction.reconstruct_predictions(cache_path, config_path)
    assert len(result.predictions) == 8
    assert result.manifest["run_label"] == config["run_label"]
    assert result.manifest["official_evaluation_authorized"] is False
    assert result.manifest["historical_window_status"] == "provisional"
    assert result.manifest["data_retrieved_at"] == config["data_retrieved_at"]
    assert tuple(date.fromisoformat(day) for day in result.manifest["evaluation_sessions"]) == expected_sessions
    assert set(result.predictions.source_type) == {"historical_reconstruction"}
    assert result.predictions.issued_at.eq("").all()
    assert set(result.predictions.model) == {"approved-logistic-id", "approved-forest-id"}
    assert result.predictions.groupby(["ticker", "model"]).size().eq(2).all()
    assert result.predictions.snapshot_id.notna().all()
    assert result.predictions.origin_feature_snapshot_id.notna().all()
    assert result.predictions.model_version.notna().all()
    assert result.predictions.training_snapshot_id.notna().all()
    assert result.predictions.evaluation_snapshot_id.eq(result.predictions.snapshot_id).all()
    assert result.predictions.evaluation_window_snapshot_id.notna().all()
    assert result.predictions.evaluation_window_snapshot_scope.str.contains("2 sessions").all()
    assert result.predictions.evaluation_snapshot_id.ne(result.predictions.evaluation_window_snapshot_id).all()
    assert result.manifest["evaluation_window_snapshot_ids"] == config["expected_evaluation_window_snapshot_ids"]
    assert result.predictions.data_snapshot_reference.eq("synthetic-cache-reference").all()

    prediction_path = tmp_path / "synthetic-predictions.csv"
    result.predictions.to_csv(prediction_path, index=False)
    evaluation = evaluation_runner.validate_files(cache_path, prediction_path, config_path)
    assert evaluation.ready, evaluation.errors
    assert evaluation.coverage_by_model_source[("approved-logistic-id", "historical_reconstruction")]["expected"] == 4


def test_incomplete_feature_history_reports_missing_prediction_slots(tmp_path):
    cache_path = tmp_path / "partial.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config_path = tmp_path / "partial-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with sqlite3.connect(cache_path) as connection:
        connection.execute("DELETE FROM bars WHERE symbol='AAA' AND session < ?",
                           (days[270].isoformat(),))
        connection.execute("DELETE FROM coverage WHERE symbol='AAA' AND session < ?",
                           (days[270].isoformat(),))
    _refresh_synthetic_cache_identity(cache_path, config_path)

    report = reconstruction.validate_reconstruction_inputs(cache_path, config_path)

    assert not report.ready
    assert report.expected_prediction_count == 8
    assert report.missing_prediction_count > 0
    assert any("feature coverage is incomplete" in error for error in report.errors)


def test_incorrect_21_session_snapshot_id_blocks_reconstruction(tmp_path):
    cache_path = tmp_path / "window-snapshot-mismatch.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config["expected_evaluation_window_snapshot_ids"]["AAA"] = "incorrect-snapshot-id"
    config_path = tmp_path / "window-snapshot-mismatch.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = reconstruction.validate_reconstruction_inputs(cache_path, config_path)

    assert not report.ready
    assert any("21-session evaluation window snapshot ID mismatch for AAA" in error
               for error in report.errors)


def test_unapproved_or_missing_artifacts_block_validation(tmp_path):
    cache_path = tmp_path / "missing-artifact.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config_path = tmp_path / "missing-artifact-config.json"
    config["model_artifacts_by_ticker"]["AAA"]["approved-logistic-id"]["approved"] = False
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = reconstruction.validate_reconstruction_inputs(cache_path, config_path)

    assert not report.ready
    assert any("approval is unresolved" in error for error in report.errors)

    config["model_artifacts_by_ticker"]["AAA"]["approved-logistic-id"]["approved"] = True
    config["model_artifacts_by_ticker"]["AAA"]["approved-logistic-id"]["artifact_path"] = "missing.pkl"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    missing_report = reconstruction.validate_reconstruction_inputs(cache_path, config_path)
    assert not missing_report.ready
    assert any("missing or unreadable" in error for error in missing_report.errors)


def test_unresolved_threshold_and_cutoff_after_first_origin_block_reconstruction(tmp_path):
    cache_path = tmp_path / "cutoff.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config_path = tmp_path / "cutoff-config.json"
    config["model_thresholds"]["AAA"]["approved-logistic-id"] = None
    config_path.write_text(json.dumps(config), encoding="utf-8")

    threshold_report = reconstruction.validate_reconstruction_inputs(cache_path, config_path)
    assert not threshold_report.ready
    assert any("threshold" in error.lower() for error in threshold_report.errors), threshold_report.errors

    config["model_thresholds"]["AAA"]["approved-logistic-id"] = 0.55
    first_target = date.fromisoformat(config["expected_periods_by_source"]["historical_reconstruction"]["start_date"])
    first_origin = reconstruction._previous_session(first_target, days[0])
    manifest_path = tmp_path / "AAA" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["exclusive_outcome_cutoff"] = (first_origin + timedelta(days=1)).isoformat()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    revised_manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    for entry in config["model_artifacts_by_ticker"]["AAA"].values():
        entry["manifest_sha256"] = revised_manifest_sha
    config_path.write_text(json.dumps(config), encoding="utf-8")

    cutoff_report = reconstruction.validate_reconstruction_inputs(cache_path, config_path)
    assert not cutoff_report.ready
    assert any("cutoff is after first prediction origin" in error for error in cutoff_report.errors)


def test_selection_fold_reaching_exclusive_cutoff_blocks_reconstruction(tmp_path):
    cache_path = tmp_path / "fold-leakage.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config_path = tmp_path / "fold-leakage-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    manifest_path = tmp_path / "AAA" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["outer_folds"][-1]["end"] = "2025-11-03"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    for entry in config["model_artifacts_by_ticker"]["AAA"].values():
        entry["manifest_sha256"] = manifest_sha
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = reconstruction.validate_reconstruction_inputs(cache_path, config_path)

    assert not report.ready
    assert any("validation fold reaches" in error for error in report.errors)


def test_provisional_december_endpoint_derives_expected_xnys_window():
    reference = datetime.fromisoformat("2026-12-10T20:14:00-05:00")
    dates = evaluation_runner._last21_completed_sessions(reference)
    config = {
        "evaluation_kind": "official",
        "final_run_reference_at": reference.isoformat(),
        "expected_periods_by_source": {
            "historical_reconstruction": {
                "start_date": dates[0].isoformat(),
                "end_date": dates[-1].isoformat(),
                "session_count": 21,
            },
        },
    }

    assert dates[0] == date(2026, 11, 10)
    assert dates[-1] == date(2026, 12, 9)
    assert reconstruction._source_dates(config) == dates

    config["expected_periods_by_source"]["historical_reconstruction"]["end_date"] = "2026-12-10"
    with pytest.raises(reconstruction.ReconstructionInputError, match="does not match"):
        reconstruction._source_dates(config)


def test_retrieval_after_reference_preserves_december_10_historical_window():
    reference = datetime.fromisoformat("2026-12-11T13:30:00+08:00")
    retrieved_at = datetime.fromisoformat("2026-12-11T13:16:48.793195Z")
    dates = evaluation_runner._last21_completed_sessions(reference)
    config = {
        "evaluation_kind": "official",
        "final_run_reference_at": reference.isoformat(),
        "data_retrieved_at": retrieved_at.isoformat(),
        "expected_periods_by_source": {
            "historical_reconstruction": {
                "start_date": dates[0].isoformat(),
                "end_date": dates[-1].isoformat(),
                "session_count": 21,
            },
        },
    }

    assert retrieved_at > reference
    assert dates[0] == date(2026, 11, 11)
    assert dates[-1] == date(2026, 12, 10)
    assert reconstruction._source_dates(config) == dates


def test_future_bars_and_unpublished_splits_do_not_change_origin_features(tmp_path):
    cache_path = tmp_path / "causal.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    origin = days[280]
    target = days[281]
    start = days[0]
    feature_schedule = sessions(start, days[-1])
    with sqlite3.connect(cache_path) as connection:
        original, original_snapshot = reconstruction._origin_features(
            connection, "AAA", origin, target, start, feature_schedule,
        )
        future_days = days[281:]
        connection.execute(
            "UPDATE bars SET close=close * 20, high=high * 20, low=low * 20 "
            "WHERE symbol='AAA' AND session >= ?", (future_days[0].isoformat(),),
        )
        connection.execute(
            "INSERT INTO splits VALUES (?, ?, ?, ?, ?)",
            ("future-split", "AAA", days[270].isoformat(), days[290].isoformat(), 2.0),
        )
        changed, changed_snapshot = reconstruction._origin_features(
            connection, "AAA", origin, target, start, feature_schedule,
        )

    pd.testing.assert_frame_equal(original, changed)
    assert original_snapshot.snapshot_id == changed_snapshot.snapshot_id


def test_cli_validation_only_reports_readiness_without_creating_output(tmp_path, capsys):
    cache_path = tmp_path / "cli.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config_path = tmp_path / "cli-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    output_dir = tmp_path / "never-create-in-validation-only"

    status = reconstruction_cli.main([
        "--cache", str(cache_path), "--config", str(config_path),
        "--output-dir", str(output_dir), "--validate-only",
    ])
    report = json.loads(capsys.readouterr().out)

    assert status == 0
    assert report["ready"] is True
    assert report["expected_prediction_count"] == 8
    assert not output_dir.exists()


def test_cli_refuses_unready_inputs_and_never_writes_predictions(tmp_path, capsys):
    cache_path = tmp_path / "cli-unready.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config["snapshot_approved"] = False
    config_path = tmp_path / "cli-unready-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    output_dir = tmp_path / "blocked-output"

    status = reconstruction_cli.main([
        "--cache", str(cache_path), "--config", str(config_path),
        "--output-dir", str(output_dir),
    ])
    report = json.loads(capsys.readouterr().err)

    assert status == 2
    assert report["ready"] is False
    assert any("snapshot is not marked approved" in error for error in report["errors"])
    assert not output_dir.exists()


def test_cli_missing_cache_returns_structured_failure_without_creating_database(tmp_path, capsys):
    existing_cache = tmp_path / "source.sqlite"
    days, cutoff = _write_synthetic_cache(existing_cache)
    config = _synthetic_runner_config(existing_cache, tmp_path, days, cutoff)
    config_path = tmp_path / "missing-cache-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    missing_cache = tmp_path / "missing.sqlite"

    status = reconstruction_cli.main([
        "--cache", str(missing_cache), "--config", str(config_path), "--validate-only",
    ])
    report = json.loads(capsys.readouterr().out)

    assert status == 2
    assert report["ready"] is False
    assert any("cache" in error.lower() for error in report["errors"])
    assert not missing_cache.exists()


def test_cli_exports_synthetic_records_and_refuses_output_overwrite(tmp_path, capsys):
    cache_path = tmp_path / "cli-export.sqlite"
    days, cutoff = _write_synthetic_cache(cache_path)
    config = _synthetic_runner_config(cache_path, tmp_path, days, cutoff)
    config_path = tmp_path / "cli-export-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    output_dir = tmp_path / "synthetic-reconstruction-output"

    status = reconstruction_cli.main([
        "--cache", str(cache_path), "--config", str(config_path),
        "--output-dir", str(output_dir),
    ])
    response = json.loads(capsys.readouterr().out)
    records = pd.read_csv(output_dir / "prediction_records.csv")
    assert status == 0
    assert response["ready"] is True
    assert len(records) == 8
    assert set(records.source_type) == {"historical_reconstruction"}
    assert {"reconstruction_exclusions.csv", "reconstruction_manifest.json"} <= {
        path.name for path in output_dir.iterdir()
    }

    status = reconstruction_cli.main([
        "--cache", str(cache_path), "--config", str(config_path),
        "--output-dir", str(output_dir),
    ])
    assert status == 2
    assert "refusing to overwrite" in capsys.readouterr().err.lower()
