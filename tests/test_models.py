from datetime import date

import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from quantsight.models import (
    BASELINE_NAMES,
    MODEL_NAMES,
    InsufficientHistory,
    ModelPrediction,
    fit_models,
    select_models,
    validation_folds,
)


CUTOFF = date(2025, 10, 31)


@pytest.fixture(scope="module")
def fitted(model_frame):
    selection = select_models(model_frame, cutoff=CUTOFF)
    return fit_models(model_frame, selection, cutoff=CUTOFF)


def test_chronological_folds_embargo_label_dates_and_use_fixed_lengths(model_frame):
    folds = validation_folds(model_frame, cutoff=CUTOFF)
    assert len(folds) == 3 and len(folds[0].train) >= 756
    for fold in folds:
        assert len(fold.validation) == 63
        assert fold.train.target_date.max() < fold.validation.index.min()
        assert fold.validation.target_date.max() < CUTOFF
    assert folds[0].validation.index[-1] < folds[1].validation.index[0]
    assert folds[1].validation.index[-1] < folds[2].validation.index[0]


def test_real_model_families_use_paired_settings_and_feature_dimensions(fitted):
    models = fitted.models
    base = models["logistic_standard"].estimator
    assert isinstance(base.named_steps["scale"], StandardScaler)
    assert isinstance(base.named_steps["classifier"], LogisticRegression)
    assert isinstance(models["forest_standard"].estimator, RandomForestClassifier)
    for family, names in (("logistic", ("C",)), ("forest", ("max_depth", "min_samples_leaf"))):
        standard = models[f"{family}_standard"]
        regime = models[f"{family}_regime"]
        if family == "logistic":
            left = standard.estimator.named_steps["classifier"]
            right = regime.estimator.named_steps["classifier"]
        else:
            left, right = standard.estimator, regime.estimator
            assert left.n_estimators == 200 and left.random_state == 42
        assert all(left.get_params()[key] == right.get_params()[key] for key in names)
        assert len(regime.columns) == len(standard.columns) + 4
    assert set(fitted.selection.validation_scores) == set(MODEL_NAMES + BASELINE_NAMES)
    assert all(len(scores) == 3 for scores in fitted.selection.validation_scores.values())
    assert set(fitted.selection.validation_origins) == {
        day for series in fitted.selection.validation_probabilities.values() for day in series.index
    }


def test_predictions_explanations_and_baselines(fitted, model_frame):
    row = model_frame.loc[date(2026, 11, 30)].copy()
    row[["return_1d", "macd_histogram", "sma_20_gap", "rsi_14"]] = [-0.001, 0.005, 0.03, 60.0]
    predictions = fitted.predict(row)
    assert set(predictions) == set(MODEL_NAMES + BASELINE_NAMES)
    assert predictions["always_up"].predicted_up
    assert not predictions["persistence"].predicted_up
    assert predictions["technical_rule"].predicted_up
    assert predictions["training_majority"].probability_up is None
    for name in MODEL_NAMES:
        probability = predictions[name].probability_up
        assert 0 <= probability <= 1
        assert predictions[name].predicted_up == (probability > 0.5)
    name = fitted.selection.headline
    explanation = fitted.explain(row, name)
    assert len(explanation) == 3
    for item in explanation:
        changed = row.copy()
        changed[item.feature] = item.training_median
        replacement = fitted.predict(changed)[name].probability_up
        assert item.effect_on_probability == pytest.approx(predictions[name].probability_up - replacement)


def test_probability_thresholds_and_insufficient_history(model_frame):
    assert ModelPrediction.from_probability(0.50) == ModelPrediction(False, 0.50, True)
    assert ModelPrediction.from_probability(0.56) == ModelPrediction(True, 0.56, False)
    assert ModelPrediction.from_probability(0.55).low_confidence is False
    with pytest.raises(InsufficientHistory):
        validation_folds(model_frame.iloc[:600], cutoff=CUTOFF)
    one_class = model_frame.assign(actual_up=pd.Series(True, index=model_frame.index, dtype="boolean"))
    with pytest.raises(InsufficientHistory, match="both classes"):
        validation_folds(one_class, cutoff=CUTOFF)
