from datetime import date, timedelta

import pandas as pd
import pytest

from quantsight.metrics import compare_candidates, score_by_regime, summarize


def _rows(actual=(0, 0, 1, 1, 1), predicted=(0, 1, 1, 1, 0), model="logistic_standard"):
    signals = len(actual)
    return pd.DataFrame({
        "target_date": [date(2026, 11, 2) + timedelta(days=i) for i in range(signals)],
        "model": model,
        "actual_up": pd.array(actual, dtype="boolean"),
        "predicted_up": pd.array(predicted, dtype="boolean"),
        "probability_up": [0.51 if label else 0.49 for label in predicted],
        "low_confidence": True,
        "trend": ["Bullish", "Sideways", "Bearish", "Bullish", "Bearish"][:signals],
        "high_volatility": [False, True, True, False, True][:signals],
    })


def test_binary_scores_and_confusion_matrix_match_hand_counted_outcomes():
    score = summarize(_rows(), eligible_sessions=6)
    assert score.samples == 5 and score.coverage == pytest.approx(5 / 6)
    assert score.actual_up == 3 and score.actual_not_up == 2
    assert score.confusion_matrix == ((1, 1), (1, 2))
    assert score.accuracy == pytest.approx(0.6)
    assert score.balanced_accuracy == pytest.approx((1 / 2 + 2 / 3) / 2)
    assert score.precision == score.recall == score.f1 == pytest.approx(2 / 3)
    assert score.brier == pytest.approx((3 * 0.49 ** 2 + 2 * 0.51 ** 2) / 5)
    assert score.low_confidence_count == 5


def test_pending_empty_and_single_class_measures_are_safe():
    row = _rows((0, None), (0, 1))
    score = summarize(row, eligible_sessions=1)
    assert score.samples == 1 and score.accuracy == 1
    assert score.balanced_accuracy is None and score.precision is None
    assert score.recall is None and score.f1 is None
    empty = summarize(row.iloc[1:], eligible_sessions=0)
    assert empty.samples == 0 and empty.accuracy is None and empty.coverage is None
    assert empty.confusion_matrix == ((0, 0), (0, 0))


def test_model_comparison_requires_identical_dates_and_reports_paired_deltas():
    standard = _rows()
    regime = _rows(predicted=(0, 0, 1, 1, 1), model="logistic_regime")
    result = compare_candidates(pd.concat([standard, regime]), eligible_sessions=5)
    delta = result.set_index("model").loc["logistic_regime", "regime_delta"]
    assert delta == pytest.approx(1 - (1 / 2 + 2 / 3) / 2)
    with pytest.raises(ValueError, match="same target dates"):
        compare_candidates(pd.concat([standard, regime.iloc[1:]]), eligible_sessions=5)
    contradictory = regime.copy()
    contradictory.loc[0, "actual_up"] = True
    with pytest.raises(ValueError, match="actual outcomes"):
        compare_candidates(pd.concat([standard, contradictory]), eligible_sessions=5)


def test_regime_breakdown_counts_match_and_exclude_pending():
    rows = _rows((0, 0, 1, 1, None))
    summary = score_by_regime(rows).set_index("condition")
    assert summary.loc["Bullish", "samples"] == 2
    assert summary.loc["Sideways", "samples"] == 1
    assert summary.loc["Bearish", "samples"] == 1
    assert summary.loc["High volatility", "samples"] == 2
    assert summary.loc["Normal volatility", "samples"] == 2
