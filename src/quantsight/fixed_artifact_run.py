"""Save per-ticker weights using the approved AAPL fixed settings."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import pickle
import subprocess
import sys

import numpy as np
import pandas as pd
import scipy
import sklearn

from quantsight.cohort import fit_fixed_models
from quantsight.optimization import COHORT, OPTIMIZATION_CUTOFF, cached_research_frame


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def environment_versions() -> dict[str, str]:
    return {
        "python": sys.version.split()[0],
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
    }


def read_approved_aapl(reference_dir: Path) -> tuple[dict, str]:
    manifest = json.loads((reference_dir / "manifest.json").read_text())
    artifact_path = reference_dir / "frozen-models.pkl"
    artifact_hash = file_sha256(artifact_path)
    if manifest.get("ticker") != "AAPL" or manifest.get("frozen_artifact_sha256") != artifact_hash:
        raise ValueError("The approved AAPL artifact does not match its manifest.")
    current = environment_versions()
    if any(current.get(key) != value for key, value in manifest.get("environment", {}).items()):
        raise RuntimeError("The current environment is incompatible with the approved AAPL artifact.")
    return manifest, artifact_hash


def _settings(model: dict) -> dict:
    specification = dict(model["specification"])
    specification["parameters"] = list(specification["parameters"])
    return {
        "specification": specification,
        "columns": list(model["columns"]),
        "calibration": model["calibration"],
        "threshold": float(model["threshold"]),
    }


def model_metadata(role: str, model: dict, index: int = 1) -> dict:
    estimator = model["estimator"]
    calibrator = model.get("calibrator")
    specification = model["specification"]
    return {
        "model_identifier": f"{role}-{index}-{specification['family']}",
        "role": role,
        "family": specification["family"],
        "estimator_class": f"{type(estimator).__module__}.{type(estimator).__qualname__}",
        "estimator_library": "scikit-learn",
        "estimator_version": sklearn.__version__,
        "calibrator_class": (
            f"{type(calibrator).__module__}.{type(calibrator).__qualname__}"
            if calibrator is not None else None
        ),
        "calibration": model["calibration"],
        "threshold": float(model["threshold"]),
        "ordered_feature_columns": list(model["columns"]),
        "validation_evidence": model["validation_evidence"],
    }


def save_fixed_artifact(
    output_dir: Path,
    *,
    ticker: str,
    fitted: dict,
    snapshot_id: str,
    source_manifest: dict,
    source_artifact_sha256: str,
    dataset_reference: str,
    dataset_sha256: str,
    git_commit: str,
    environment: dict[str, str],
) -> dict:
    """Write a new ticker artifact and manifest without replacing prior output."""
    if ticker not in COHORT or ticker == "AAPL":
        raise ValueError("Choose one of MSFT, NVDA, AMZN, or TSLA; the approved AAPL artifact is immutable.")
    if output_dir.exists():
        raise FileExistsError(f"Output already exists; choose a new directory: {output_dir}")
    if not dataset_reference:
        raise ValueError("A dataset reference is required.")
    if len(dataset_sha256) != 64 or any(
        character not in "0123456789abcdefABCDEF"
        for character in dataset_sha256
    ):
        raise ValueError("The dataset SHA-256 must contain 64 hexadecimal characters.")
    if fitted["latest_training_target"] >= OPTIMIZATION_CUTOFF:
        raise ValueError("Fitted training targets must precede the exclusive training cutoff.")

    actual_environment = environment_versions()
    if any(environment.get(key) != value for key, value in actual_environment.items() if key in environment):
        raise RuntimeError("Supplied environment metadata does not match the running environment.")
    environment = actual_environment

    models = [
        *(model_metadata("champion", model, index) for index, model in enumerate(fitted["champion"], start=1)),
        model_metadata("baseline", fitted["baseline"]),
    ]
    payload = pickle.dumps(fitted, protocol=pickle.HIGHEST_PROTOCOL)
    manifest = {
        "policy": source_manifest["policy"],
        "artifact_type": "fixed-settings-per-ticker-v1",
        "ticker": ticker,
        "source": source_manifest["source"],
        "feed": source_manifest["feed"],
        "winner": source_manifest["winner"],
        "ensemble": source_manifest.get("ensemble"),
        "champion": [_settings(model) for model in fitted["champion"]],
        "baseline": _settings(fitted["baseline"]),
        "model_metadata": models,
        "exclusive_training_cutoff": OPTIMIZATION_CUTOFF.isoformat(),
        "latest_training_target": fitted["latest_training_target"].isoformat(),
        "training_rows": int(fitted["training_rows"]),
        "snapshot_id": snapshot_id,
        "evaluation_dataset_reference": dataset_reference,
        "evaluation_dataset_sha256": dataset_sha256,
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": environment,
        "git_commit": git_commit,
        "configuration_transfer": {
            "source_ticker": "AAPL",
            "source_artifact_sha256": source_artifact_sha256,
            "method": "fit_fixed_models",
            "re_optimized": False,
        },
        "frozen_artifact_sha256": sha256(payload).hexdigest(),
    }
    output_dir.mkdir(parents=True, exist_ok=False)
    (output_dir / "frozen-models.pkl").write_bytes(payload)
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def read_fixed_artifact(directory: Path, ticker: str) -> tuple[dict, dict]:
    """Load a saved ticker model after checking its manifest and payload hash."""
    manifest = json.loads((directory / "manifest.json").read_text())
    payload = (directory / "frozen-models.pkl").read_bytes()
    if manifest.get("ticker") != ticker or sha256(payload).hexdigest() != manifest.get("frozen_artifact_sha256"):
        raise ValueError("The saved artifact or ticker does not match its manifest.")

    expected_environment = manifest.get("environment")
    actual_environment = environment_versions()

    if ticker == "AAPL" and isinstance(expected_environment, dict):
        legacy_keys = {"python", "pandas", "scikit_learn"}
        if set(expected_environment) == legacy_keys:
            expected_environment = {
                **expected_environment,
                "numpy": "2.5.5",
                "scipy": "1.18.1",
            }

    if not isinstance(expected_environment, dict) or expected_environment != actual_environment:
        raise RuntimeError(
            f"Saved artifact environment {expected_environment} does not match "
            f"the running environment {actual_environment}."
        )

    return manifest, pickle.loads(payload)


def run_fixed_artifact(
    *, ticker: str, cache: Path, reference_dir: Path, output_dir: Path,
    dataset_reference: str, git_commit: str,
) -> dict:
    if ticker not in COHORT or ticker == "AAPL":
        raise ValueError("Choose one of MSFT, NVDA, AMZN, or TSLA.")
    if output_dir.exists():
        raise FileExistsError(f"Output already exists; choose a new directory: {output_dir}")

    source_manifest, source_artifact_sha256 = read_approved_aapl(reference_dir)
    expected_environment = source_manifest["environment"]
    actual_environment = environment_versions()
    if any(actual_environment.get(key) != value for key, value in expected_environment.items()):
        raise RuntimeError(
            f"Use the approved environment {expected_environment}; current environment is {actual_environment}."
        )

    dataset_sha256 = file_sha256(cache)
    snapshot, frame = cached_research_frame(cache, ticker)
    fitted = fit_fixed_models(frame, source_manifest)
    if file_sha256(cache) != dataset_sha256:
        raise RuntimeError("The cached dataset changed while the model was being fitted.")
    return save_fixed_artifact(
        output_dir,
        ticker=ticker,
        fitted=fitted,
        snapshot_id=snapshot.snapshot_id,
        source_manifest=source_manifest,
        source_artifact_sha256=source_artifact_sha256,
        dataset_reference=dataset_reference,
        dataset_sha256=dataset_sha256,
        git_commit=git_commit,
        environment=actual_environment,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", choices=COHORT[1:], required=True)
    parser.add_argument("--cache", type=Path, default=Path(".quantsight/alpaca-sip.sqlite"))
    parser.add_argument("--reference-dir", type=Path, default=Path(".quantsight/optimization-aapl-v1"))
    parser.add_argument("--dataset-reference", required=True)
    parser.add_argument("--output", type=Path, required=True, help="A new, Git-ignored output directory.")
    args = parser.parse_args()
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip()
        manifest = run_fixed_artifact(
            ticker=args.ticker,
            cache=args.cache,
            reference_dir=args.reference_dir,
            output_dir=args.output,
            dataset_reference=args.dataset_reference,
            git_commit=commit,
        )
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        parser.error(str(error))
    print(f"Saved {args.ticker} fixed-settings artifacts to {args.output}")
    print(f"Training rows: {manifest['training_rows']}; latest target: {manifest['latest_training_target']}")
    print(f"Artifact SHA-256: {manifest['frozen_artifact_sha256']}")


if __name__ == "__main__":
    main()
