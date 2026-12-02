from datetime import date

import pandas as pd

from quantsight.backtest import BENCHMARK_START
from quantsight.cohort import fit_fixed_models, fixed_predictions, matched_scores


def test_fixed_settings_fit_each_stock_with_its_own_prebenchmark_outcomes(model_frame):
    spec = {"family": "logistic", "feature_set": "technical", "parameters": [1.0], "class_weight": "balanced"}
    settings = {"specification": spec, "calibration": "sigmoid", "threshold": 0.55}
    manifest = {"champion": [settings], "baseline": {**settings, "threshold": 0.50}}
    apple = fit_fixed_models(model_frame, manifest)
    different = model_frame.assign(actual_up=~model_frame.actual_up)
    microsoft = fit_fixed_models(different, manifest)
    assert apple["latest_training_target"] == microsoft["latest_training_target"] == date(2025, 10, 30)
    assert apple["champion"][0]["specification"] == microsoft["champion"][0]["specification"]
    assert apple["champion"][0]["threshold"] == microsoft["champion"][0]["threshold"] == .55

    end = date(2025, 11, 7)
    scores = fixed_predictions(model_frame, "AAPL", apple, date(2025, 1, 1), end)
    other = fixed_predictions(different, "MSFT", microsoft, BENCHMARK_START, end)
    assert scores.target_date.min() == other.target_date.min() == BENCHMARK_START
    left = scores.loc[scores.model.eq("champion")].probability_up
    right = other.loc[other.model.eq("champion")].probability_up
    assert not left.to_list() == right.to_list()


def test_cohort_scoring_uses_only_shared_observed_targets_and_preserves_coverage():
    days = [date(2026, 11, day) for day in (2, 3, 4)]
    left = pd.DataFrame({"ticker": "AAPL", "model": "champion", "target_date": days,
                         "actual_up": [True, False, True], "predicted_up": [True, True, False],
                         "probability_up": [.6, .6, .4], "low_confidence": [False] * 3})
    right = left.iloc[1:].assign(ticker="MSFT", actual_up=[False, None])
    result = matched_scores({"AAPL": left, "MSFT": right}, eligible_sessions=3)
    assert list(result.ticker) == ["AAPL", "MSFT"]
    assert result.samples.eq(1).all() and result.coverage.eq(1 / 3).all()
    assert result.accuracy.eq(0).all()
