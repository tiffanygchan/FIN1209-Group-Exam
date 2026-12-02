from datetime import date

import pandas as pd
import pytest

from quantsight.features import STANDARD_FEATURES
from quantsight.optimization import (
    OPTIMIZATION_CUTOFF,
    Candidate,
    _ranked_winner,
    cached_research_frame,
    make_outer_folds,
    score_frozen,
    tune_decision,
)
from quantsight.optimization_features import extra_features


def test_extra_features_are_causal_and_do_not_bridge_market_gaps():
    days = pd.RangeIndex(330)
    stock = pd.DataFrame({"close": 100.0 + days, "volume": 1000.0 + days}, index=days)
    proxy = pd.DataFrame({"close": 500.0 + 2 * days, "volume": 1200.0}, index=days)
    original = extra_features(stock, proxy)
    assert original.loc[100, "relative_return_5"] == pytest.approx(200 / 195 - 700 / 690)
    assert original.loc[100, "volume_change_1d"] == pytest.approx(1100 / 1099 - 1)
    assert original.loc[100, "return_10"] == pytest.approx(200 / 190 - 1)
    proxy.loc[200, "close"] = float("nan")
    stock.loc[250:, "close"] *= 2
    stock.loc[250:, "volume"] *= 10
    proxy.loc[250:, "close"] *= 3
    modified = extra_features(stock, proxy)
    pd.testing.assert_frame_equal(original.iloc[:200], modified.iloc[:200])
    assert pd.isna(modified.loc[205, "relative_return_5"])
    assert pd.notna(modified.loc[206, "relative_return_5"])
    assert pd.isna(modified.loc[254, "market_sma_50_slope_5"])


def test_flat_prices_have_zero_adjusted_momentum():
    data = pd.DataFrame({"close": [100.0] * 80, "volume": [1000.0] * 80})
    result = extra_features(data, data)
    assert result.iloc[-1].volatility_adjusted_momentum_20 == 0


def test_fixed_outer_targets_and_training_embargo_ignore_previously_scored_dates(model_frame):
    outer = make_outer_folds(model_frame)
    changed = model_frame.copy()
    post_cutoff = changed.target_date.ge(OPTIMIZATION_CUTOFF)
    changed.loc[post_cutoff, "actual_up"] = True
    changed.loc[post_cutoff, "rsi_14"] = -999.0
    assert len(outer) == 3
    for left, right in zip(outer, make_outer_folds(changed), strict=True):
        assert len(left.scheduled_targets) == len(left.validation) == 63
        assert left.train.target_date.max() < left.validation.index.min()
        assert left.validation.target_date.max() < OPTIMIZATION_CUTOFF
        pd.testing.assert_frame_equal(left.train, right.train)
        pd.testing.assert_frame_equal(left.validation, right.validation)
    assert outer[-1].scheduled_targets[-1] == date(2025, 10, 30)


def test_missing_rows_reduce_coverage_without_moving_a_fixed_window(model_frame):
    original = make_outer_folds(model_frame)
    missing = original[0].validation.index[10]
    revised = make_outer_folds(model_frame.drop(index=missing))
    assert revised[0].scheduled_targets.equals(original[0].scheduled_targets)
    assert len(revised[0].scheduled_targets) == 63 and len(revised[0].validation) == 62
    assert missing not in revised[0].validation.index


def test_threshold_uses_oof_and_can_reduce_up_calls_without_abstention():
    raw = pd.Series([0.51, 0.53, 0.56, 0.57] * 3, index=pd.RangeIndex(12))
    actual = pd.Series([0, 0, 1, 1] * 3, index=raw.index)
    policy = tune_decision(raw, actual, [raw.index[:4], raw.index[4:8], raw.index[8:]])
    predicted = policy.probabilities(raw).gt(policy.threshold)
    assert predicted.astype(int).tolist() == actual.tolist()
    assert len(predicted) == len(actual)


def test_model_selection_requires_accuracy_gain_and_no_larger_up_call_bias():
    summary = pd.DataFrame({
        "method": ["phase3_forest", "biased", "balanced"],
        "mean_balanced_accuracy": [0.51, 0.59, 0.54],
        "up_call_gap": [0.20, -0.25, 0.10],
        "brier": [0.25, 0.24, 0.24],
    }).set_index("method")
    assert _ranked_winner(summary, ("biased", "balanced")) == "balanced"
    assert _ranked_winner(summary, ("biased",)) == "phase3_forest"


def test_missing_ticker_history_fails_without_opening_network(tmp_path):
    with pytest.raises(ValueError, match="cached histories"):
        cached_research_frame(tmp_path / "missing.sqlite", "NVDA")
    assert not (tmp_path / "missing.sqlite").exists()


def test_candidate_constructs_weighted_estimators_and_keeps_original_columns():
    candidate = Candidate("logistic", "technical", (1.0,), "balanced")
    assert candidate.columns == STANDARD_FEATURES
    assert candidate.estimator().named_steps["classifier"].class_weight == "balanced"


def test_frozen_scoring_ignores_outcomes_and_applies_its_saved_threshold(model_frame):
    candidate = Candidate("logistic", "technical", (1.0,))
    fitting = model_frame.iloc[:90]
    fit = candidate.estimator().fit(fitting[list(candidate.columns)].astype(float), fitting.actual_up.astype(int))
    model = {"estimator": fit, "columns": candidate.columns, "calibrator": None,
             "calibration": "raw", "threshold": 0.55}
    frozen = {"champion": (model,), "baseline": {**model, "threshold": 0.50}}
    observations = model_frame.iloc[100:104].copy()
    observations.loc[observations.index[-1], "features_ready"] = False
    first = score_frozen(frozen, observations)
    observations["actual_up"] = ~observations.actual_up
    pd.testing.assert_frame_equal(first, score_frozen(frozen, observations))
    assert len(first) == 6 and "actual_up" not in first.columns
    assert first.predicted_up.eq(first.probability_up.gt(first.threshold)).all()
