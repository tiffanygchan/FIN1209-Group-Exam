"""Controlled optimization using only pre-benchmark outcomes."""

from collections.abc import Sequence
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
import os
import sqlite3
from statistics import mean

import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, brier_score_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from quantsight.backtest import BENCHMARK_ORIGIN
from quantsight.data import MarketSnapshot, _snapshot
from quantsight.metrics import summarize
from quantsight.models import (
    FOLD_COUNT, FOLD_LENGTH, FOREST_GRID, LOGISTIC_GRID, InsufficientHistory,
    ValidationFold, _training_rows, validation_folds,
)
from quantsight.optimization_features import FEATURE_SETS, build_optimization_features
from quantsight.provider import HISTORY_START, MARKET_PROXY
from quantsight.sessions import sessions


OPTIMIZATION_CUTOFF = BENCHMARK_ORIGIN
COHORT = ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")
THRESHOLDS = (0.50, 0.45, 0.55)
PHASE3 = "phase3_forest"
CHALLENGERS = ("decision_only", "logistic", "forest", "boosting")
POLICY = "quantsight-optimization-v1"


@dataclass(frozen=True)
class Candidate:
    family: str
    feature_set: str
    parameters: tuple[float, ...]
    class_weight: str | None = None

    @property
    def columns(self) -> tuple[str, ...]:
        return FEATURE_SETS[self.feature_set]

    def estimator(self):
        if self.family == "logistic":
            return Pipeline([
                ("scale", StandardScaler()),
                ("classifier", LogisticRegression(C=self.parameters[0], max_iter=1000,
                                                  class_weight=self.class_weight)),
            ])
        if self.family == "forest":
            return RandomForestClassifier(
                n_estimators=200, max_depth=int(self.parameters[0]),
                min_samples_leaf=int(self.parameters[1]), class_weight=self.class_weight,
                random_state=42,
            )
        if self.family == "boosting":
            return HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=7,
                                                  min_samples_leaf=30, early_stopping=False,
                                                  random_state=42)
        raise ValueError(f"Unsupported estimator family {self.family}.")


@dataclass(frozen=True)
class Decision:
    calibration: str
    threshold: float
    calibrator: LogisticRegression | None = None
    mean_balanced_accuracy: float | None = None
    brier: float | None = None

    def probabilities(self, raw: pd.Series) -> pd.Series:
        if self.calibrator is None:
            return raw
        p = self.calibrator.predict_proba(raw.to_numpy().reshape(-1, 1))[:, 1]
        return pd.Series(p, index=raw.index)


@dataclass(frozen=True)
class OuterFold:
    train: pd.DataFrame
    validation: pd.DataFrame
    scheduled_targets: pd.Index


@dataclass
class Experiment:
    winner: str
    scores: pd.DataFrame
    fold_scores: pd.DataFrame
    predictions: pd.DataFrame
    tuning: pd.DataFrame
    ensemble_note: str
    frozen: dict


def cached_research_frame(database: Path, ticker: str) -> tuple[MarketSnapshot, pd.DataFrame]:
    """Read an immutable cache prefix without fetching or inspecting later outcomes."""
    if ticker not in COHORT:
        raise ValueError(f"Choose a ticker from {', '.join(COHORT)}.")
    if not database.is_file():
        raise ValueError(f"The cached histories for {ticker} and SPY are unavailable.")
    schedule = sessions(HISTORY_START, OPTIMIZATION_CUTOFF)
    allowed = tuple(schedule.index[schedule.index < OPTIMIZATION_CUTOFF])
    as_of = schedule.loc[allowed[-1], "available_at"].to_pydatetime()
    uri = database.resolve().as_uri() + "?mode=ro"
    if os.environ.get("QUANTSIGHT_IMMUTABLE_CACHE") == "1":
        uri += "&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        connection.execute("BEGIN")
        available = connection.execute("""
            SELECT count(DISTINCT symbol) FROM bars
            WHERE symbol IN (?, ?) AND session < ?
            """, (ticker, MARKET_PROXY, OPTIMIZATION_CUTOFF.isoformat())).fetchone()[0]
        if available != 2:
            raise ValueError(f"The cached histories for {ticker} and SPY are unavailable.")
        snapshot = _snapshot(connection, ticker, (ticker, MARKET_PROXY), allowed,
                             HISTORY_START, allowed[-1], as_of, None)
    return snapshot, build_optimization_features(snapshot, schedule)


def make_outer_folds(frame: pd.DataFrame) -> tuple[OuterFold, ...]:
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError("Forecast origins must be unique and sorted chronologically.")
    legal = _training_rows(frame, OPTIMIZATION_CUTOFF)
    schedule = sessions(OPTIMIZATION_CUTOFF - timedelta(days=450), OPTIMIZATION_CUTOFF)
    dates = schedule.index[schedule.index < OPTIMIZATION_CUTOFF]
    targets = dates[-FOLD_COUNT * FOLD_LENGTH:]
    folds = []
    for first in range(0, len(targets), FOLD_LENGTH):
        block = targets[first:first + FOLD_LENGTH]
        origin = dates[dates.get_loc(block[0]) - 1]
        validation = legal.loc[legal.target_date.isin(block)]
        if validation.actual_up.nunique() != 2:
            raise InsufficientHistory("Each fixed evaluation window needs both classes.")
        folds.append(OuterFold(_training_rows(legal, origin), validation, block))
    return tuple(folds)


def _sigmoid(raw: pd.Series, actual: pd.Series) -> LogisticRegression:
    return LogisticRegression(C=1e6, max_iter=1000).fit(raw.to_numpy().reshape(-1, 1), actual)


def tune_decision(raw: pd.Series, actual: pd.Series, blocks: Sequence[pd.Index]) -> Decision:
    """Compare raw and calibrated thresholds on later inner validation blocks."""
    if len(blocks) < 2 or not raw.index.equals(actual.index):
        raise ValueError("Decision tuning requires aligned probabilities and chronological blocks.")
    if any(left[-1] >= right[0] for left, right in zip(blocks, blocks[1:])):
        raise ValueError("Decision tuning blocks must be disjoint and chronological.")
    history = blocks[0]
    later = []
    for block in blocks[1:]:
        calibrator = _sigmoid(raw.loc[history], actual.loc[history])
        current = raw.loc[block]
        later.append((actual.loc[block], current, Decision("sigmoid", 0.50, calibrator).probabilities(current)))
        history = history.append(block)

    options = []
    for mode, column in (("raw", 1), ("sigmoid", 2)):
        y = pd.concat([split[0] for split in later])
        p = pd.concat([split[column] for split in later])
        brier = float(brier_score_loss(y, p))
        for threshold in THRESHOLDS:
            scores = [balanced_accuracy_score(split[0], split[column].gt(threshold)) for split in later]
            options.append(Decision(mode, threshold, mean_balanced_accuracy=mean(scores), brier=brier))
    best = min(options, key=lambda choice: (-choice.mean_balanced_accuracy, choice.brier,
                                            abs(choice.threshold - 0.50), choice.calibration != "raw"))
    calibration = _sigmoid(raw, actual) if best.calibration == "sigmoid" else None
    return Decision(best.calibration, best.threshold, calibration, best.mean_balanced_accuracy, best.brier)


def _matrix(frame: pd.DataFrame, columns: tuple[str, ...]) -> pd.DataFrame:
    return frame.loc[:, list(columns)].astype(float)


def _fit(candidate: Candidate, train: pd.DataFrame):
    return candidate.estimator().fit(_matrix(train, candidate.columns), train.actual_up.astype(int))


class InnerSearch:
    """Reuse inner probabilities across screening, tuning, and baseline checks."""

    def __init__(self, folds: tuple[ValidationFold, ...], scope: str):
        self.folds = folds
        self.scope = scope
        self.raw: dict[Candidate, pd.Series] = {}
        self.decisions: dict[Candidate, Decision] = {}
        self.blocks = [fold.validation.index for fold in folds]
        self.actual = pd.concat([fold.validation.actual_up for fold in folds]).astype(int)
        self.log: list[dict] = []

    def probabilities(self, candidate: Candidate) -> pd.Series:
        if candidate not in self.raw:
            pieces = []
            for fold in self.folds:
                model = _fit(candidate, fold.train)
                p = model.predict_proba(_matrix(fold.validation, candidate.columns))[:, 1]
                pieces.append(pd.Series(p, index=fold.validation.index))
            self.raw[candidate] = pd.concat(pieces)
        return self.raw[candidate]

    def decision(self, candidate: Candidate) -> Decision:
        if candidate not in self.decisions:
            selected = tune_decision(self.probabilities(candidate), self.actual, self.blocks)
            self.decisions[candidate] = selected
            self.log.append({"scope": self.scope, **asdict(candidate),
                             "threshold": selected.threshold, "calibration": selected.calibration,
                             "inner_balanced_accuracy": selected.mean_balanced_accuracy, "inner_brier": selected.brier})
        return self.decisions[candidate]

    def best(self, candidates: Sequence[Candidate]) -> Candidate:
        for candidate in candidates:
            self.decision(candidate)
        return min(candidates, key=lambda candidate: (-self.decisions[candidate].mean_balanced_accuracy,
                                                       self.decisions[candidate].brier, len(candidate.columns),
                                                       candidate.class_weight is not None))

    def phase3(self) -> tuple[Candidate, Decision]:
        grid = [Candidate("forest", "technical", setting) for setting in FOREST_GRID]

        def rank(candidate):
            raw = self.probabilities(candidate)
            scores = [balanced_accuracy_score(self.actual.loc[block], raw.loc[block].gt(0.50))
                      for block in self.blocks]
            return -mean(scores), brier_score_loss(self.actual, raw)

        best = min(grid, key=rank)
        return best, Decision("sigmoid", 0.50, _sigmoid(self.probabilities(best), self.actual))

    def methods(self) -> dict[str, tuple[Candidate, Decision]]:
        original, decision = self.phase3()
        methods = {
            PHASE3: (original, decision),
            "phase3_raw": (original, Decision("raw", 0.50)),
            "decision_only": (original, self.decision(original)),
        }
        for family, grid, anchor in (("logistic", LOGISTIC_GRID, (0.1,)),
                                     ("forest", FOREST_GRID, original.parameters)):
            features = self.best([Candidate(family, group, anchor) for group in FEATURE_SETS]).feature_set
            candidate = self.best([Candidate(family, features, settings, weight)
                                   for settings in grid for weight in (None, "balanced")])
            methods[family] = candidate, self.decision(candidate)
        boost = Candidate("boosting", "expanded", ())
        methods["boosting"] = boost, self.decision(boost)
        return methods


def _observations(frame: pd.DataFrame, number: int) -> pd.DataFrame:
    return frame.loc[:, ["target_date", "actual_up"]].assign(origin_date=frame.index, fold=number)


def _predictions(observations: pd.DataFrame, raw: pd.Series, probability: pd.Series,
                 threshold: float | pd.Series, method: str) -> pd.DataFrame:
    output = observations.assign(method=method, raw_probability_up=raw, probability_up=probability,
                                 threshold=threshold)
    output["predicted_up"] = probability.gt(threshold)
    output["low_confidence"] = probability.between(0.45, 0.55, inclusive="neither")
    return output


def _fold_outputs(fold: OuterFold, methods: dict, number: int) -> list[pd.DataFrame]:
    raw = {}
    rows = []
    observations = _observations(fold.validation, number)
    for name, (candidate, decision) in methods.items():
        if candidate not in raw:
            model = _fit(candidate, fold.train)
            probability = model.predict_proba(_matrix(fold.validation, candidate.columns))[:, 1]
            raw[candidate] = pd.Series(probability, index=observations.index)
        baseline = raw[candidate]
        rows.append(_predictions(observations, baseline, decision.probabilities(baseline),
                                 decision.threshold, name))
    for name, signal in (("always_up", pd.Series(True, index=observations.index)),
                         ("persistence", fold.validation.return_1d.gt(0))):
        rows.append(observations.assign(method=name, predicted_up=signal, probability_up=float("nan"),
                                        low_confidence=False))
    return rows


def _scores(predictions: pd.DataFrame, folds: tuple[OuterFold, ...]) -> tuple[pd.DataFrame, pd.DataFrame]:
    by_fold = []
    aggregate = []
    total = sum(len(fold.scheduled_targets) for fold in folds)
    for method, rows in predictions.groupby("method", sort=False):
        scores = []
        for index, fold in enumerate(folds, 1):
            group = rows.loc[rows.fold.eq(index)]
            metric = summarize(group, eligible_sessions=len(fold.scheduled_targets))
            scores.append(metric.balanced_accuracy)
            by_fold.append({"method": method, "fold": index, "start": fold.scheduled_targets[0],
                            "end": fold.scheduled_targets[-1], **asdict(metric),
                            "predicted_up_rate": group.predicted_up.mean()})
        metric = summarize(rows, eligible_sessions=total)
        (tn, fp), _ = metric.confusion_matrix
        up_rate = float(rows.predicted_up.mean())
        aggregate.append({"method": method, **asdict(metric), "mean_balanced_accuracy": mean(scores),
                          "predicted_up_rate": up_rate, "actual_up_rate": metric.actual_up / metric.samples,
                          "up_call_gap": up_rate - metric.actual_up / metric.samples,
                          "not_up_recall": tn / (tn + fp), "mean_probability_up": rows.probability_up.mean()})
    return pd.DataFrame(aggregate).set_index("method"), pd.DataFrame(by_fold)


def _ranked_winner(scores: pd.DataFrame, methods: Sequence[str]) -> str:
    baseline = scores.loc[PHASE3]
    eligible = [name for name in methods if scores.loc[name, "mean_balanced_accuracy"] > baseline.mean_balanced_accuracy
                and abs(scores.loc[name, "up_call_gap"]) <= abs(baseline.up_call_gap)]
    return min(eligible, default=PHASE3, key=lambda name: (-scores.loc[name, "mean_balanced_accuracy"],
                                                          scores.loc[name, "brier"]))


def _ensemble(predictions: pd.DataFrame, scores: pd.DataFrame) -> tuple[pd.DataFrame | None, str]:
    baseline = scores.loc[PHASE3, "mean_balanced_accuracy"]
    if not all(scores.loc[name, "mean_balanced_accuracy"] > baseline for name in ("logistic", "forest")):
        return None, "Skipped because both component methods did not beat the matched Phase 3 Forest."
    left = predictions.loc[predictions.method.eq("logistic")]
    right = predictions.loc[predictions.method.eq("forest")]
    correct_left, correct_right = left.predicted_up.eq(left.actual_up), right.predicted_up.eq(right.actual_up)
    for a, b in ((correct_left, correct_right), (correct_right, correct_left)):
        mistakes = (~a).sum()
        if not mistakes or (b & ~a).sum() / mistakes < 0.10:
            return None, "Skipped because the component methods lacked complementary errors."
    ensemble = _predictions(left.loc[:, ["origin_date", "target_date", "actual_up", "fold"]],
                            (left.raw_probability_up + right.raw_probability_up) / 2,
                            (left.probability_up + right.probability_up) / 2,
                            (left.threshold + right.threshold) / 2, "ensemble")
    return ensemble, ("Evaluated the equal-weight pair. Retention requires a one-point gain "
                      "over the best single model and the Up-call-bias gate.")


def _freeze(frame: pd.DataFrame, winner: str) -> tuple[dict, list[dict]]:
    folds = validation_folds(frame, cutoff=OPTIMIZATION_CUTOFF)
    search = InnerSearch(folds, "final_fit")
    methods = search.methods()
    train = _training_rows(frame, OPTIMIZATION_CUTOFF)
    names = ("logistic", "forest") if winner == "ensemble" else (winner,)

    def freeze_one(name):
        candidate, decision = methods[name]
        return {"specification": asdict(candidate), "columns": candidate.columns,
                "estimator": _fit(candidate, train), "calibrator": decision.calibrator,
                "calibration": decision.calibration, "threshold": decision.threshold}

    return {"winner": winner, "champion": tuple(freeze_one(name) for name in names),
            "baseline": freeze_one(PHASE3), "training_rows": len(train),
            "latest_training_target": train.target_date.max()}, search.log


def score_frozen(frozen: dict, frame: pd.DataFrame) -> pd.DataFrame:
    """Produce paired forecasts from saved weights, using no target outcomes."""
    ready = frame.loc[frame.features_ready & frame.target_date.notna()]
    metadata = ready.loc[:, ["target_date"]].assign(origin_date=ready.index)
    outputs = []
    for label, components in (("phase3_forest", (frozen["baseline"],)),
                              ("champion", frozen["champion"])):
        probabilities = []
        for model in components:
            if ready.empty:
                probabilities.append(pd.Series(dtype=float, index=ready.index))
                continue
            raw = model["estimator"].predict_proba(_matrix(ready, model["columns"]))[:, 1]
            decision = Decision(model["calibration"], model["threshold"], model["calibrator"])
            probabilities.append(decision.probabilities(pd.Series(raw, index=ready.index)))
        probability = pd.concat(probabilities, axis=1).mean(axis=1)
        threshold = mean(model["threshold"] for model in components)
        outputs.append(metadata.assign(model=label, threshold=threshold, probability_up=probability,
                                       predicted_up=probability.gt(threshold)))
    return pd.concat(outputs, ignore_index=True)


def run_optimization(frame: pd.DataFrame) -> Experiment:
    legal = _training_rows(frame, OPTIMIZATION_CUTOFF)
    folds = make_outer_folds(legal)
    outputs = []
    tuning = []
    for number, fold in enumerate(folds, 1):
        cutoff = fold.validation.index[0]
        search = InnerSearch(validation_folds(fold.train, cutoff=cutoff), f"outer_{number}")
        outputs.extend(_fold_outputs(fold, search.methods(), number))
        tuning.extend(search.log)
    predictions = pd.concat(outputs)
    scores, fold_scores = _scores(predictions, folds)
    blend, note = _ensemble(predictions, scores)
    choices = list(CHALLENGERS)
    if blend is not None:
        predictions = pd.concat([predictions, blend])
        scores, fold_scores = _scores(predictions, folds)
        best_single = scores.loc[[PHASE3, *choices], "mean_balanced_accuracy"].max()
        if scores.loc["ensemble", "mean_balanced_accuracy"] >= best_single + 0.01:
            choices.append("ensemble")
        else:
            note += " The gain was below one point."
    winner = _ranked_winner(scores, choices)
    frozen, final_log = _freeze(legal, winner)
    tuning.extend(final_log)
    return Experiment(winner, scores, fold_scores, predictions, pd.DataFrame(tuning), note, frozen)
