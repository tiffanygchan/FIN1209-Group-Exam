"""Run the bounded experiment offline and save its frozen model artifacts."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import pickle
import sys

import pandas as pd
import sklearn

from quantsight.optimization import (
    COHORT, OPTIMIZATION_CUTOFF, POLICY, cached_research_frame, make_outer_folds, run_optimization,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", choices=COHORT, default="AAPL")
    parser.add_argument("--cache", type=Path, default=Path(".quantsight/alpaca-sip.sqlite"))
    parser.add_argument("--output", type=Path, required=True, help="A new, Git-ignored output directory.")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("The output directory already exists. Choose a new directory to preserve prior runs.")

    try:
        snapshot, frame = cached_research_frame(args.cache, args.ticker)
        windows = make_outer_folds(frame)
        result = run_optimization(frame)
    except ValueError as error:
        parser.error(str(error))

    args.output.mkdir(parents=True, exist_ok=False)
    models = pickle.dumps(result.frozen, protocol=pickle.HIGHEST_PROTOCOL)
    (args.output / "frozen-models.pkl").write_bytes(models)
    result.scores.to_csv(args.output / "validation-scores.csv")
    result.fold_scores.to_csv(args.output / "validation-folds.csv", index=False)
    result.predictions.to_csv(args.output / "validation-predictions.csv", index=False)
    result.tuning.to_csv(args.output / "inner-search.csv", index=False)
    manifest = {
        "policy": POLICY, "ticker": args.ticker, "source": snapshot.rows.source, "feed": snapshot.rows.feed,
        "snapshot_id": snapshot.snapshot_id, "bar_cache_fetched_at": snapshot.fetched_at,
        "exclusive_outcome_cutoff": OPTIMIZATION_CUTOFF, "frozen_at_utc": datetime.now(timezone.utc),
        "winner": result.winner, "ensemble": result.ensemble_note,
        "frozen_artifact_sha256": sha256(models).hexdigest(),
        "environment": {"python": sys.version.split()[0], "pandas": pd.__version__, "scikit_learn": sklearn.__version__},
        "outer_folds": [{"start": window.scheduled_targets[0], "end": window.scheduled_targets[-1],
                          "training_rows": len(window.train), "scored": len(window.validation)} for window in windows],
        "training_rows": result.frozen["training_rows"],
        "latest_training_target": result.frozen["latest_training_target"],
        "champion": [_settings(model) for model in result.frozen["champion"]],
        "baseline": _settings(result.frozen["baseline"]),
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, default=str, indent=2) + "\n")
    print(result.scores.to_string(float_format=lambda value: f"{value:.5f}"))
    print(f"Selected {result.winner}. {result.ensemble_note}")
    print(f"Frozen artifacts in {args.output}")


def _settings(model: dict) -> dict:
    return {key: model[key] for key in ("specification", "columns", "calibration", "threshold")}


if __name__ == "__main__":
    main()
