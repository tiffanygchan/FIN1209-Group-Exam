"""Auditable binary scores for paired, completed forecast outcomes."""

from dataclasses import asdict, dataclass

import pandas as pd


@dataclass(frozen=True)
class Scorecard:
    samples: int
    eligible_sessions: int
    coverage: float | None
    actual_not_up: int
    actual_up: int
    accuracy: float | None
    balanced_accuracy: float | None
    precision: float | None
    recall: float | None
    f1: float | None
    confusion_matrix: tuple[tuple[int, int], tuple[int, int]]
    brier: float | None
    low_confidence_count: int


def _divide(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def summarize(rows: pd.DataFrame, *, eligible_sessions: int) -> Scorecard:
    """Score one candidate. Undefined metrics stay missing."""
    outcomes = rows.loc[rows.actual_up.notna()]
    if outcomes.target_date.duplicated().any():
        raise ValueError("Score one prediction per target date and candidate.")
    n = len(outcomes)
    if eligible_sessions < n:
        raise ValueError("Eligible sessions cannot be fewer than scored forecast outcomes.")
    if outcomes.predicted_up.isna().any():
        raise ValueError("A scored outcome requires a predicted direction.")

    actual = outcomes.actual_up.astype(bool)
    predicted = outcomes.predicted_up.astype(bool)
    tp = int((actual & predicted).sum())
    tn = int((~actual & ~predicted).sum())
    fp = int((~actual & predicted).sum())
    fn = int((actual & ~predicted).sum())
    recall = _divide(tp, tp + fn)
    specificity = _divide(tn, tn + fp)
    balanced = (recall + specificity) / 2 if recall is not None and specificity is not None else None
    probabilities = outcomes.probability_up.dropna().astype(float)
    brier = None
    if len(probabilities):
        if not probabilities.between(0, 1).all():
            raise ValueError("Forecast probabilities must lie between zero and one.")
        # The caller may concatenate independently indexed candidate frames.
        values = outcomes.dropna(subset=["probability_up"])
        brier = float(((values.probability_up.astype(float) - values.actual_up.astype(int)) ** 2).mean())
    return Scorecard(
        samples=n, eligible_sessions=eligible_sessions, coverage=_divide(n, eligible_sessions),
        actual_not_up=tn + fp, actual_up=tp + fn, accuracy=_divide(tp + tn, n), balanced_accuracy=balanced,
        precision=_divide(tp, tp + fp), recall=recall, f1=_divide(2 * tp, 2 * tp + fp + fn),
        confusion_matrix=((tn, fp), (fn, tp)), brier=brier,
        low_confidence_count=int(outcomes.low_confidence.eq(True).sum()),
    )


def compare_candidates(rows: pd.DataFrame, *, eligible_sessions: int) -> pd.DataFrame:
    """Compare candidates only when target dates and actual labels match."""
    expected = None
    metrics = {}
    for name, group in rows.groupby("model", sort=False):
        actual = group.set_index("target_date").actual_up.sort_index().astype("boolean")
        if expected is not None:
            if not actual.index.equals(expected.index):
                raise ValueError("Model comparisons require the same target dates.")
            if not actual.equals(expected):
                raise ValueError("Model comparisons require identical actual outcomes.")
        else:
            expected = actual
        metrics[name] = summarize(group, eligible_sessions=eligible_sessions)

    comparison = []
    for name, metric in metrics.items():
        delta = None
        if name.endswith("_regime"):
            baseline = metrics.get(name.removesuffix("_regime") + "_standard")
            if baseline and baseline.balanced_accuracy is not None and metric.balanced_accuracy is not None:
                delta = metric.balanced_accuracy - baseline.balanced_accuracy
        comparison.append({"model": name, **asdict(metric), "regime_delta": delta})
    return pd.DataFrame(comparison)


def score_by_regime(rows: pd.DataFrame) -> pd.DataFrame:
    """Report the three trend groups and the independent volatility groups."""
    scores = []
    for name, group in rows.groupby("model", sort=False):
        groups = {
            **{trend: group.trend.eq(trend) for trend in ("Bullish", "Bearish", "Sideways")},
            "High volatility": group.high_volatility.eq(True),
            "Normal volatility": group.high_volatility.eq(False),
        }
        for condition, mask in groups.items():
            observed = group.loc[mask & group.actual_up.notna()]
            metric = summarize(observed, eligible_sessions=len(observed))
            scores.append({"model": name, "condition": condition, **asdict(metric)})
    return pd.DataFrame(scores)
