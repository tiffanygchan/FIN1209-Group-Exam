"""Matched, exploratory comparisons using fixed settings and per-stock weights."""

from dataclasses import asdict
from datetime import date

import pandas as pd

from quantsight.backtest import BENCHMARK_START
from quantsight.metrics import summarize
from quantsight.models import _baseline_predictions, _training_rows, validation_folds
from quantsight.optimization import OPTIMIZATION_CUTOFF, Candidate, InnerSearch, _fit, _sigmoid, score_frozen


def fit_fixed_models(frame: pd.DataFrame, manifest: dict) -> dict:
    """Apply the already chosen settings to one stock's earlier outcomes."""
    search = InnerSearch(validation_folds(frame, cutoff=OPTIMIZATION_CUTOFF), "fixed_cohort")
    training = _training_rows(frame, OPTIMIZATION_CUTOFF)

    def fit(settings: dict) -> dict:
        contract = settings["specification"]
        candidate = Candidate(contract["family"], contract["feature_set"], tuple(contract["parameters"]),
                              contract["class_weight"])
        mode = settings["calibration"]
        if mode not in {"raw", "sigmoid"}:
            raise ValueError(f"Unsupported saved calibration mode {mode}.")
        calibrated = _sigmoid(search.probabilities(candidate), search.actual) if mode == "sigmoid" else None
        return {"specification": asdict(candidate), "columns": candidate.columns, "estimator": _fit(candidate, training),
                "calibrator": calibrated, "calibration": mode, "threshold": float(settings["threshold"])}

    return {"champion": tuple(fit(model) for model in manifest["champion"]),
            "baseline": fit(manifest["baseline"]), "latest_training_target": training.target_date.max(),
            "training_rows": len(training)}


def fixed_predictions(frame: pd.DataFrame, ticker: str, fitted: dict, start: date, end: date) -> pd.DataFrame:
    """Replay the fixed weights on targets after their pre-benchmark fit window."""
    inputs = frame.loc[frame.features_ready & frame.target_date.notna()]
    inputs = inputs.loc[inputs.target_date.between(max(start, BENCHMARK_START), end)]
    outputs = score_frozen(fitted, inputs)
    baseline = _baseline_predictions(inputs, bool(_training_rows(frame, OPTIMIZATION_CUTOFF).actual_up.mean() > .5))
    rules = [inputs.loc[:, ["target_date"]].assign(origin_date=inputs.index, model=name, threshold=float("nan"),
                                                 probability_up=float("nan"), predicted_up=prediction)
             for name, prediction in baseline.items()]
    rows = pd.concat([outputs, *rules], ignore_index=True)
    rows["actual_up"] = rows.origin_date.map(inputs.actual_up).astype("boolean")
    rows["correct"] = rows.predicted_up.eq(rows.actual_up).astype("boolean")
    rows["low_confidence"] = (rows.probability_up - rows.threshold).abs().lt(.05)
    return rows.assign(ticker=ticker).sort_values(["target_date", "model"], ignore_index=True)


def matched_scores(observations: dict[str, pd.DataFrame], *, eligible_sessions: int) -> pd.DataFrame:
    """Score every provided ticker and model on their common completed target dates."""
    support = [set(rows.loc[rows.actual_up.notna(), "target_date"]) for rows in observations.values()]
    common_targets = set.intersection(*support) if support else set()
    result = []
    for ticker, rows in observations.items():
        for name, candidates in rows.groupby("model", sort=False):
            matched = candidates.loc[candidates.target_date.isin(common_targets)]
            score = summarize(matched, eligible_sessions=eligible_sessions)
            result.append({"ticker": ticker, "model": name, **asdict(score)})
    return pd.DataFrame(result)
