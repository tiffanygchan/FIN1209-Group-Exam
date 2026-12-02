"""Chronological model selection, probability calibration, and technical baselines."""

from dataclasses import dataclass, field
from datetime import date
from statistics import mean

import pandas as pd
from sklearn.base import ClassifierMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, brier_score_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from quantsight.features import REGIME_FEATURES, STANDARD_FEATURES


MODEL_NAMES = ("logistic_standard", "logistic_regime", "forest_standard", "forest_regime")
BASELINE_NAMES = ("always_up", "persistence", "training_majority", "technical_rule")
MIN_TRAINING_ROWS = 756
FOLD_LENGTH = 63
FOLD_COUNT = 3
LOGISTIC_GRID = ((0.1,), (1.0,), (10.0,))
FOREST_GRID = ((3, 30), (3, 10), (6, 30), (6, 10))


class InsufficientHistory(ValueError):
    """There are too few usable, chronological observations to fit a model."""


@dataclass(frozen=True)
class ValidationFold:
    train: pd.DataFrame
    validation: pd.DataFrame


@dataclass(frozen=True)
class ModelSelection:
    cutoff: date
    settings: dict[str, tuple[float, ...]]
    headline: str
    baseline: str
    validation_scores: dict[str, tuple[float, ...]]
    validation_brier: dict[str, float]
    validation_origins: tuple[date, ...]
    validation_probabilities: dict[str, pd.Series] = field(repr=False, compare=False)


@dataclass(frozen=True)
class ModelPrediction:
    predicted_up: bool
    probability_up: float | None
    low_confidence: bool | None

    @classmethod
    def from_probability(cls, probability: float) -> "ModelPrediction":
        return cls(probability > 0.50, probability, 0.45 < probability < 0.55)


@dataclass(frozen=True)
class FeatureEffect:
    feature: str
    value: float
    training_median: float
    effect_on_probability: float


@dataclass(frozen=True)
class CalibratedModel:
    estimator: ClassifierMixin
    calibrator: LogisticRegression
    columns: tuple[str, ...]
    medians: pd.Series

    def probability(self, features: pd.DataFrame) -> pd.Series:
        raw = self.estimator.predict_proba(features)[:, 1]
        calibrated = self.calibrator.predict_proba(raw.reshape(-1, 1))[:, 1]
        return pd.Series(calibrated, index=features.index)


@dataclass(frozen=True)
class FittedModels:
    selection: ModelSelection
    cutoff: date
    models: dict[str, CalibratedModel]
    majority_up: bool

    def predict_many(self, frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
        output = {}
        for name, model in self.models.items():
            p_up = model.probability(_matrix(frame, model.columns))
            output[name] = pd.DataFrame({
                "predicted_up": p_up.gt(0.50), "probability_up": p_up,
                "low_confidence": p_up.gt(0.45) & p_up.lt(0.55),
            })
        for name, prediction in _baseline_predictions(frame, self.majority_up).items():
            output[name] = pd.DataFrame({
                "predicted_up": prediction, "probability_up": float("nan"),
                "low_confidence": pd.NA,
            })
        return output

    def predict(self, row: pd.Series) -> dict[str, ModelPrediction]:
        predictions = self.predict_many(row.to_frame().T)
        return {name: _first_prediction(values) for name, values in predictions.items()}

    def explain(self, row: pd.Series, name: str) -> tuple[FeatureEffect, ...]:
        """Change one input at a time to its training median and rescore it."""
        model = self.models[name]
        original = _matrix(row.to_frame().T, model.columns)
        variants = []
        for column in model.columns:
            replacement = original.iloc[0].copy()
            replacement[column] = model.medians[column]
            variants.append(replacement)
        probes = pd.DataFrame([original.iloc[0], *variants], columns=list(model.columns))
        probabilities = model.probability(probes).to_list()
        effects = [FeatureEffect(column, float(original.iloc[0][column]),
                                 float(model.medians[column]), probabilities[0] - changed)
                   for column, changed in zip(model.columns, probabilities[1:], strict=True)]
        return tuple(sorted(effects, key=lambda effect: abs(effect.effect_on_probability), reverse=True)[:3])


def _first_prediction(values: pd.DataFrame) -> ModelPrediction:
    first = values.iloc[0]
    if pd.isna(first.probability_up):
        return ModelPrediction(bool(first.predicted_up), None, None)
    return ModelPrediction.from_probability(float(first.probability_up))


def _training_rows(frame: pd.DataFrame, cutoff: date) -> pd.DataFrame:
    ready = frame.loc[frame.features_ready & frame.actual_up.notna() & frame.target_date.notna()]
    return ready.loc[(ready.index < cutoff) & ready.target_date.lt(cutoff)]


def _require_classes(frame: pd.DataFrame) -> None:
    if frame.actual_up.nunique() != 2:
        raise InsufficientHistory("Each training and validation window needs both classes.")


def validation_folds(frame: pd.DataFrame, *, cutoff: date) -> tuple[ValidationFold, ...]:
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError("Forecast origins must be unique and sorted chronologically.")
    known = _training_rows(frame, cutoff)
    validation_size = FOLD_COUNT * FOLD_LENGTH
    if len(known) < MIN_TRAINING_ROWS + validation_size:
        raise InsufficientHistory("Insufficient labeled history for training and three validation folds.")

    recent = known.iloc[-validation_size:]
    folds = []
    for offset in range(0, validation_size, FOLD_LENGTH):
        validation = recent.iloc[offset:offset + FOLD_LENGTH]
        first_origin = validation.index[0]
        train = known.loc[(known.index < first_origin) & known.target_date.lt(first_origin)]
        if len(train) < MIN_TRAINING_ROWS:
            raise InsufficientHistory("Insufficient training rows after excluding overlapping outcomes.")
        _require_classes(train)
        _require_classes(validation)
        folds.append(ValidationFold(train, validation))
    return tuple(folds)


def _matrix(frame: pd.DataFrame, columns: tuple[str, ...]) -> pd.DataFrame:
    return frame.loc[:, list(columns)].astype("float64")


def _columns(name: str) -> tuple[str, ...]:
    return STANDARD_FEATURES + REGIME_FEATURES if name.endswith("_regime") else STANDARD_FEATURES


def _estimator(name: str, settings: tuple[float, ...]) -> ClassifierMixin:
    if name.startswith("logistic_"):
        return Pipeline([("scale", StandardScaler()),
                         ("classifier", LogisticRegression(C=settings[0], max_iter=1000))])
    return RandomForestClassifier(max_depth=int(settings[0]), min_samples_leaf=int(settings[1]),
                                  n_estimators=200, random_state=42)


def _out_of_fold(name: str, settings: tuple[float, ...], folds: tuple[ValidationFold, ...]
                 ) -> tuple[tuple[float, ...], float, pd.Series]:
    probabilities = []
    scores = []
    columns = _columns(name)
    for fold in folds:
        model = _estimator(name, settings)
        model.fit(_matrix(fold.train, columns), fold.train.actual_up.astype(int))
        raw = model.predict_proba(_matrix(fold.validation, columns))[:, 1]
        probabilities.append(pd.Series(raw, index=fold.validation.index))
        scores.append(float(balanced_accuracy_score(fold.validation.actual_up.astype(int), raw > 0.50)))
    combined = pd.concat(probabilities)
    actual = pd.concat([fold.validation.actual_up for fold in folds]).astype(int)
    return tuple(scores), float(brier_score_loss(actual, combined)), combined


def _baseline_predictions(frame: pd.DataFrame, majority_up: bool) -> dict[str, pd.Series]:
    return {
        "always_up": pd.Series(True, index=frame.index),
        "persistence": frame.return_1d.gt(0),
        "training_majority": pd.Series(majority_up, index=frame.index),
        "technical_rule": frame.macd_histogram.gt(0) & frame.sma_20_gap.gt(0)
                          & frame.rsi_14.between(50, 70),
    }


def _majority(frame: pd.DataFrame) -> bool:
    return bool(frame.actual_up.mean() > 0.50)


def _baseline_scores(folds: tuple[ValidationFold, ...]) -> dict[str, tuple[float, ...]]:
    scores = {name: [] for name in BASELINE_NAMES}
    for fold in folds:
        actual = fold.validation.actual_up.astype(int)
        for name, prediction in _baseline_predictions(fold.validation, _majority(fold.train)).items():
            scores[name].append(float(balanced_accuracy_score(actual, prediction.astype(int))))
    return {name: tuple(sequence) for name, sequence in scores.items()}


def select_models(frame: pd.DataFrame, *, cutoff: date) -> ModelSelection:
    folds = validation_folds(frame, cutoff=cutoff)
    settings = {}
    scores = _baseline_scores(folds)
    brier = {}
    raw_probabilities = {}
    for family, grid in (("logistic", LOGISTIC_GRID), ("forest", FOREST_GRID)):
        standard, regime = f"{family}_standard", f"{family}_regime"
        choices = {choice: _out_of_fold(standard, choice, folds) for choice in grid}
        best = min(grid, key=lambda choice: (-mean(choices[choice][0]), choices[choice][1]))
        settings[family] = best
        scores[standard], brier[standard], raw_probabilities[standard] = choices[best]
        scores[regime], brier[regime], raw_probabilities[regime] = _out_of_fold(regime, best, folds)

    headline = min(MODEL_NAMES, key=lambda name: (-mean(scores[name]), brier[name]))
    baseline = max(BASELINE_NAMES, key=lambda name: mean(scores[name]))
    origins = tuple(day for fold in folds for day in fold.validation.index)
    return ModelSelection(cutoff, settings, headline, baseline, scores, brier, origins, raw_probabilities)


def fit_models(frame: pd.DataFrame, selection: ModelSelection, *, cutoff: date) -> FittedModels:
    if cutoff < selection.cutoff:
        raise ValueError("A model cannot be fitted before its configuration was selected.")
    folds = validation_folds(frame, cutoff=cutoff)
    train = _training_rows(frame, cutoff)
    _require_classes(train)
    calibration_labels = pd.concat([fold.validation.actual_up for fold in folds]).astype(int)
    models = {}
    for name in MODEL_NAMES:
        params = selection.settings[name.split("_", 1)[0]]
        if cutoff == selection.cutoff:
            raw = selection.validation_probabilities[name]
            if not raw.index.equals(calibration_labels.index):
                raise ValueError("Model selection and calibration must use the same validation dates.")
        else:
            _, _, raw = _out_of_fold(name, params, folds)
        calibrator = LogisticRegression(C=1e6, max_iter=1000)
        calibrator.fit(raw.to_numpy().reshape(-1, 1), calibration_labels)
        columns = _columns(name)
        features = _matrix(train, columns)
        estimator = _estimator(name, params)
        estimator.fit(features, train.actual_up.astype(int))
        models[name] = CalibratedModel(estimator, calibrator, columns, features.median())
    return FittedModels(selection, cutoff, models, _majority(train))
