from datetime import date
from hashlib import sha256
import json
import pickle

import numpy as np
import pytest

from quantsight.cohort import fit_fixed_models
from quantsight.fixed_artifact_run import read_fixed_artifact, save_fixed_artifact
from quantsight.optimization import OPTIMIZATION_CUTOFF, score_frozen
from quantsight.models import _training_rows


def _source_manifest():
    logistic = {
        "specification": {
            "family": "logistic", "feature_set": "technical", "parameters": [1.0],
            "class_weight": "balanced",
        },
        "calibration": "sigmoid",
        "threshold": 0.55,
    }
    forest = {
        "specification": {
            "family": "forest", "feature_set": "technical", "parameters": [6, 10],
            "class_weight": None,
        },
        "calibration": "sigmoid",
        "threshold": 0.50,
    }
    return {
        "policy": "quantsight-optimization-v1",
        "ticker": "AAPL",
        "source": "Alpaca",
        "feed": "sip",
        "winner": "logistic",
        "ensemble": "Skipped for the approved AAPL configuration.",
        "environment": {"python": "3.12.16", "pandas": "3.1.2", "scikit_learn": "1.9.1"},
        "champion": [logistic],
        "baseline": forest,
    }


def _fit(model_frame):
    manifest = _source_manifest()
    fitted = fit_fixed_models(model_frame, manifest)
    return manifest, fitted


def _save(output, model_frame, fitted=None, source=None):
    if source is None or fitted is None:
        source, fitted = _fit(model_frame)
    return save_fixed_artifact(
        output,
        ticker="MSFT",
        fitted=fitted,
        snapshot_id="msft-training-snapshot",
        source_manifest=source,
        source_artifact_sha256="a" * 64,
        dataset_reference="alpaca-sip-2026-12-09-a347729d",
        dataset_sha256="b" * 64,
        git_commit="c" * 40,
        environment=source["environment"],
    )


def test_saved_artifact_round_trips_metadata_thresholds_and_ordered_columns(tmp_path, model_frame):
    output = tmp_path / "fixed-msft-v1"
    source, fitted = _fit(model_frame)
    manifest = _save(output, model_frame, fitted=fitted, source=source)
    expected_training = _training_rows(model_frame, OPTIMIZATION_CUTOFF)

    loaded_manifest, loaded = read_fixed_artifact(output, "MSFT")
    assert loaded_manifest == manifest
    assert loaded_manifest["snapshot_id"] == "msft-training-snapshot"
    assert loaded_manifest["evaluation_dataset_reference"] == "alpaca-sip-2026-12-09-a347729d"
    assert loaded_manifest["exclusive_training_cutoff"] == OPTIMIZATION_CUTOFF.isoformat()
    assert loaded_manifest["latest_training_target"] == expected_training.target_date.max().isoformat()
    assert loaded_manifest["training_rows"] == len(expected_training)
    assert loaded_manifest["configuration_transfer"]["re_optimized"] is False
    assert loaded_manifest["environment"]["numpy"]
    assert loaded_manifest["environment"]["scipy"]
    assert len(loaded_manifest["model_metadata"]) == 2
    assert loaded_manifest["model_metadata"][0]["model_identifier"] == "champion-1-logistic"
    assert loaded_manifest["model_metadata"][0]["estimator_version"] == loaded_manifest["environment"]["scikit_learn"]
    assert loaded_manifest["model_metadata"][0]["ordered_feature_columns"] == loaded_manifest["champion"][0]["columns"]
    assert len(loaded_manifest["model_metadata"][0]["validation_evidence"]["folds"]) == 3
    assert loaded_manifest["model_metadata"][0]["validation_evidence"]["calibration"]["method"] == "sigmoid"
    assert loaded_manifest["champion"][0]["threshold"] == 0.55
    assert loaded_manifest["baseline"]["threshold"] == 0.50
    assert loaded_manifest["champion"][0]["columns"] == list(fitted["champion"][0]["columns"])
    assert loaded_manifest["frozen_artifact_sha256"] == sha256((output / "frozen-models.pkl").read_bytes()).hexdigest()

    predictions = score_frozen(loaded, model_frame)
    champion = predictions.loc[predictions.model.eq("champion")]
    baseline = predictions.loc[predictions.model.eq("phase3_forest")]
    assert champion.threshold.eq(0.55).all()
    assert baseline.threshold.eq(0.50).all()
    assert champion.predicted_up.equals(champion.probability_up.gt(champion.threshold))
    assert baseline.predicted_up.equals(baseline.probability_up.gt(baseline.threshold))


def test_fit_and_saved_metadata_exclude_targets_at_or_after_cutoff(tmp_path, model_frame):
    source, original = _fit(model_frame)
    changed = model_frame.copy()
    post_cutoff = changed.target_date.ge(OPTIMIZATION_CUTOFF)
    known_post_cutoff = post_cutoff & changed.actual_up.notna()
    changed.loc[known_post_cutoff, "actual_up"] = ~changed.loc[known_post_cutoff, "actual_up"].astype(bool)
    changed.loc[post_cutoff, "rsi_14"] = -999.0
    changed_fit = fit_fixed_models(changed, source)
    expected_training = _training_rows(model_frame, OPTIMIZATION_CUTOFF)

    assert original["training_rows"] == changed_fit["training_rows"] == len(expected_training)
    expected_target = expected_training.target_date.max()
    assert original["latest_training_target"] == changed_fit["latest_training_target"] == expected_target
    before = score_frozen(original, model_frame.loc[model_frame.target_date.lt(OPTIMIZATION_CUTOFF)])
    after = score_frozen(changed_fit, changed.loc[changed.target_date.lt(OPTIMIZATION_CUTOFF)])
    assert np.allclose(before.probability_up, after.probability_up)

    output = tmp_path / "fixed-msft-v1"
    manifest = _save(output, model_frame, fitted=original, source=source)
    assert date.fromisoformat(manifest["latest_training_target"]) < OPTIMIZATION_CUTOFF
    assert manifest["exclusive_training_cutoff"] == OPTIMIZATION_CUTOFF.isoformat()


def test_saving_msft_leaves_existing_aapl_reference_untouched(tmp_path, model_frame):
    aapl_dir = tmp_path / "optimization-aapl-v1"
    aapl_dir.mkdir()
    aapl_payload = pickle.dumps({"approved": "aapl"})
    (aapl_dir / "frozen-models.pkl").write_bytes(aapl_payload)
    (aapl_dir / "manifest.json").write_text(json.dumps({"ticker": "AAPL"}))
    before = {path.name: path.read_bytes() for path in aapl_dir.iterdir()}

    _save(tmp_path / "fixed-msft-v1", model_frame)

    assert {path.name: path.read_bytes() for path in aapl_dir.iterdir()} == before


def test_saving_refuses_aapl_and_never_overwrites_existing_output(tmp_path, model_frame):
    source, fitted = _fit(model_frame)
    output = tmp_path / "already-there"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("keep")
    args = {
        "fitted": fitted,
        "snapshot_id": "snapshot",
        "source_manifest": source,
        "source_artifact_sha256": "a" * 64,
        "dataset_reference": "dataset",
        "dataset_sha256": "b" * 64,
        "git_commit": "c" * 40,
        "environment": source["environment"],
    }
    with pytest.raises(FileExistsError):
        save_fixed_artifact(output, ticker="MSFT", **args)
    with pytest.raises(ValueError, match="AAPL artifact is immutable"):
        save_fixed_artifact(tmp_path / "aapl-copy", ticker="AAPL", **args)
    assert marker.read_text() == "keep"
    assert not (tmp_path / "aapl-copy").exists()


def test_loader_rejects_a_tampered_artifact(tmp_path, model_frame):
    output = tmp_path / "fixed-msft-v1"
    _save(output, model_frame)
    (output / "frozen-models.pkl").write_bytes(b"changed")
    with pytest.raises(ValueError, match="does not match its manifest"):
        read_fixed_artifact(output, "MSFT")

def test_dataset_sha256_rejects_non_hexadecimal_value(tmp_path, model_frame):
    source, fitted = _fit(model_frame)
    with pytest.raises(ValueError, match="64 hexadecimal"):
        save_fixed_artifact(
            tmp_path / "invalid-hash",
            ticker="MSFT",
            fitted=fitted,
            snapshot_id="snapshot",
            source_manifest=source,
            source_artifact_sha256="a" * 64,
            dataset_reference="dataset",
            dataset_sha256="g" * 64,
            git_commit="c" * 40,
            environment=source["environment"],
        )


def test_environment_mismatch_rejected_before_unpickling(
    tmp_path, model_frame, monkeypatch
):
    output = tmp_path / "environment-mismatch"
    _save(output, model_frame)
    manifest_path = output / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["environment"]["python"] = "0.0.0"
    manifest_path.write_text(json.dumps(manifest))

    def forbidden_loads(payload):
        raise AssertionError("Unpickling occurred before environment validation.")

    monkeypatch.setattr(pickle, "loads", forbidden_loads)

    with pytest.raises(RuntimeError, match="does not match"):
        read_fixed_artifact(output, "MSFT")


def test_legacy_aapl_missing_dependencies_rejected(tmp_path, monkeypatch):
    from hashlib import sha256

    output = tmp_path / "legacy-aapl"
    output.mkdir()
    payload = pickle.dumps({"legacy": True})
    (output / "frozen-models.pkl").write_bytes(payload)

    current = __import__(
        "quantsight.fixed_artifact_run",
        fromlist=["environment_versions"],
    ).environment_versions()

    legacy_environment = {
        key: current[key]
        for key in ("python", "pandas", "scikit_learn")
    }

    manifest = {
        "ticker": "AAPL",
        "frozen_artifact_sha256": sha256(payload).hexdigest(),
        "environment": legacy_environment,
    }
    (output / "manifest.json").write_text(json.dumps(manifest))

    def forbidden_loads(payload):
        raise AssertionError("Unpickling occurred before environment validation.")

    monkeypatch.setattr(pickle, "loads", forbidden_loads)

    with pytest.raises(RuntimeError, match="does not match"):
        read_fixed_artifact(output, "AAPL")
