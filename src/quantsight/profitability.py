"""Auditable long-or-cash profitability simulation for existing forecasts.

This module consumes prediction rows and immutable market snapshots. It does
not fit models, create predictions, fetch data, or depend on the dashboard.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from math import isclose, isfinite
from typing import Any

import pandas as pd

from quantsight.data import MarketSnapshot
from quantsight.metrics import summarize
from quantsight.provider import Bar, Split
from quantsight.sessions import sessions, utc_time


DEFAULT_ALLOCATIONS = {
    "AAPL": 2_000.0,
    "MSFT": 2_000.0,
    "NVDA": 2_000.0,
    "AMZN": 2_000.0,
    "TSLA": 2_000.0,
}
LIVE_SOURCE = "live_forecast"
REPLAY_SOURCE = "historical_reconstruction"
PREDICTION_COLUMNS = (
    "ticker", "origin_date", "target_date", "model", "predicted_up", "probability_up",
    "threshold", "low_confidence", "actual_up", "correct", "source_type", "issued_at",
    "fit_cutoff", "selection_cutoff", "snapshot_id", "model_version", "policy",
    "run_id", "run_label", "configuration_version", "code_revision", "run_timestamp", "data_cutoff_at",
    "target_open", "target_close",
    "scoring_eligible", "timing_eligible", "trading_eligible",
    "exclusion_reason",
)


@dataclass(frozen=True)
class ProfitabilityConfig:
    """Trading assumptions for one independent portfolio simulation.

    ``transaction_cost_rate`` is the approved combined per-side allowance.
    ``slippage_rate`` is an additional per-side rate, zero by default so the
    approved allowance is not double-counted. Both are charged on transaction
    value. Pass explicit thresholds when the prediction rows do not carry one.
    """

    starting_capital: float = 10_000.0
    allocations: Mapping[str, float] = field(default_factory=lambda: dict(DEFAULT_ALLOCATIONS))
    transaction_cost_rate: float = 0.001
    slippage_rate: float = 0.0
    confidence_band: float = 0.05
    primary_model: str = "logistic"
    comparison_model: str = "phase3_forest"
    model_thresholds: Mapping[tuple[str, str], float] = field(default_factory=dict)
    start_date: date | None = None
    end_date: date | None = None
    run_timestamp: datetime | None = None
    run_id: str | None = None
    run_label: str | None = None
    configuration_version: str | None = None
    code_revision: str | None = None
    data_cutoff_at: datetime | None = None

    def __post_init__(self) -> None:
        allocations = {str(ticker).strip().upper(): float(amount)
                       for ticker, amount in self.allocations.items()}
        if len(allocations) != len(self.allocations):
            raise ValueError("Stock allocation tickers must be unique after normalization.")
        if "SPY" in allocations:
            raise ValueError("SPY is market context only and cannot receive a portfolio allocation.")
        if not allocations or any(not ticker for ticker in allocations):
            raise ValueError("At least one stock allocation is required.")
        if any(not isfinite(amount) or amount <= 0 for amount in allocations.values()):
            raise ValueError("Every stock allocation must be a finite positive amount.")
        if not isfinite(self.starting_capital) or self.starting_capital <= 0:
            raise ValueError("Starting capital must be finite and positive.")
        if not isclose(sum(allocations.values()), self.starting_capital, rel_tol=1e-10, abs_tol=1e-8):
            raise ValueError("Stock allocations must add up to starting capital.")
        rates = (self.transaction_cost_rate, self.slippage_rate)
        if any(not isfinite(rate) or rate < 0 for rate in rates) or sum(rates) >= 1:
            raise ValueError("Per-side cost and slippage rates must be nonnegative and sum to less than one.")
        if not isfinite(self.confidence_band) or not 0 <= self.confidence_band <= 1:
            raise ValueError("The confidence band must be between zero and one.")
        if not self.primary_model or not self.comparison_model or self.primary_model == self.comparison_model:
            raise ValueError("Configure distinct primary and comparison model names.")
        if self.start_date is not None and self.end_date is not None and self.start_date > self.end_date:
            raise ValueError("Start date must be on or before end date.")
        if self.run_timestamp is not None and self.run_timestamp.utcoffset() is None:
            raise ValueError("Run timestamp must include a timezone.")
        if self.data_cutoff_at is not None and self.data_cutoff_at.utcoffset() is None:
            raise ValueError("Data cutoff timestamp must include a timezone.")
        if self.run_label is not None and not self.run_label.strip():
            raise ValueError("Run label must be nonempty when provided.")
        for key, threshold in self.model_thresholds.items():
            if (not isinstance(key, tuple) or len(key) != 2 or
                    not 0 <= float(threshold) <= 1 or not isfinite(float(threshold))):
                raise ValueError("Model thresholds use (ticker, model) keys and values from zero to one.")
        object.__setattr__(self, "allocations", allocations)
        thresholds = {(str(ticker).strip().upper(), str(model)): float(value)
                      for (ticker, model), value in self.model_thresholds.items()}
        object.__setattr__(self, "model_thresholds", thresholds)

    @property
    def cost_rate_per_side(self) -> float:
        """Return the combined transaction-cost and slippage rate per side."""
        return self.transaction_cost_rate + self.slippage_rate


@dataclass(frozen=True)
class ProfitabilityResult:
    """Structured records and summaries produced by :func:`run_profitability`."""

    summary: pd.DataFrame
    prediction_records: pd.DataFrame
    trade_ledger: pd.DataFrame
    daily_portfolio: pd.DataFrame
    benchmark_daily: pd.DataFrame
    benchmark_performance: pd.DataFrame
    exclusions: pd.DataFrame
    low_confidence: pd.DataFrame
    complete: bool
    incomplete_reasons: tuple[str, ...]


@dataclass(frozen=True)
class _PriceBook:
    bars: Mapping[tuple[str, date], Bar]
    raw_bars: Mapping[tuple[str, date], Bar]
    invalid: Mapping[tuple[str, date], str]
    splits: tuple[Split, ...]


def run_profitability(
    predictions: pd.DataFrame,
    snapshots: Mapping[str, MarketSnapshot] | Iterable[MarketSnapshot],
    config: ProfitabilityConfig | None = None,
    *,
    model_identifiers: Iterable[str] | None = None,
) -> ProfitabilityResult:
    """Score existing predictions and simulate strategy and buy-and-hold.

    ``predictions`` may be a ``BacktestEngine`` result (``model`` column) or
    optimization output (``method`` column). ``snapshots`` contains the
    read-only ``MarketSnapshot`` objects that supplied bars and corporate
    actions. By default the returned tables retain both configured model runs
    and all exclusions. ``model_identifiers`` lets a caller deliberately run
    one or more exact configured identifiers independently, which is useful
    when reporting model/source groups with different date ranges.

    Returns are ``None`` in the summary if a required position or benchmark
    value cannot be determined. Partial calculations remain available in the
    ledger, but are marked incomplete rather than presented as valid results.
    """
    config = config or ProfitabilityConfig()
    frame = _normalize_predictions(predictions)
    snapshot_list = _snapshot_list(snapshots)
    prices = _build_price_book(snapshot_list, set(config.allocations))
    start, end = _evaluation_dates(frame, config)
    in_range_schedule = sessions(start, end)
    if in_range_schedule.empty:
        raise ValueError("The evaluation date range contains no U.S. trading sessions.")
    if start not in in_range_schedule.index or end not in in_range_schedule.index:
        raise ValueError("Evaluation start and end dates must be U.S. trading sessions.")
    origins = [origin for origin in frame.origin_date.dropna() if origin < start]
    full_schedule = sessions(min([start, *origins]), end)
    schedule = full_schedule.loc[start:end]
    evaluation_days = tuple(schedule.index)

    models = (_resolve_model_subset(frame.model.astype(str).unique(), model_identifiers)
              if model_identifiers is not None
              else _resolve_models(frame.model.astype(str).unique(), config))
    exclusions = [
        _exclusion(str(row.ticker), row.target_date, str(row.model), "ticker_not_in_portfolio",
                   row.source_type)
        for _, row in frame.loc[
            ~frame.ticker.isin(config.allocations) & frame.target_date.between(start, end)
        ].iterrows()
    ]
    frame = frame.loc[frame.model.isin(models)].copy()
    frame = frame.loc[frame.ticker.isin(config.allocations)].copy()
    frame = frame.loc[frame.target_date.between(start, end)].copy()
    _reject_duplicate_predictions(frame)
    prediction_records, prediction_exclusions = _prepare_predictions(frame, full_schedule, prices, config)
    exclusions.extend(prediction_exclusions)
    trades: list[dict[str, Any]] = []
    daily_rows: list[dict[str, Any]] = []
    benchmark_rows: list[dict[str, Any]] = []
    benchmark_summaries: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    incomplete_reasons: list[str] = []

    source_types = tuple(dict.fromkeys(prediction_records.source_type.astype(str)))
    missing_by_group: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for model in models:
        for source_type in source_types:
            group_rows = prediction_records.loc[
                prediction_records.model.eq(model)
                & prediction_records.source_type.eq(source_type)
            ]
            missing = _missing_prediction_exclusions(
                group_rows, (model,), source_type, evaluation_days, config.allocations,
            )
            missing_by_group[(model, source_type)] = missing
            exclusions.extend(missing)

            model_trades, model_daily, strategy_complete, strategy_reasons = _simulate_strategy(
                group_rows, prices, schedule, config, model, source_type,
            )
            benchmark_daily, benchmark_summary, benchmark_complete, benchmark_reasons = _simulate_benchmark(
                prices, schedule, config, model, source_type,
            )
            trades.extend(model_trades)
            daily_rows.extend(model_daily)
            benchmark_rows.extend(benchmark_daily)
            benchmark_summaries.append(benchmark_summary)
            incomplete_reasons.extend(strategy_reasons)
            incomplete_reasons.extend(benchmark_reasons)

            score = _directional_score(group_rows)
            complete = strategy_complete and benchmark_complete
            strategy_ending = model_daily[-1]["ending_value"] if model_daily else None
            benchmark_ending = benchmark_summary["ending_value"] if benchmark_complete else None
            if not strategy_complete:
                strategy_ending = None
            if not benchmark_complete:
                benchmark_ending = None
            strategy_profit = strategy_ending - config.starting_capital if strategy_ending is not None else None
            benchmark_profit = benchmark_ending - config.starting_capital if benchmark_ending is not None else None
            strategy_return = strategy_profit / config.starting_capital if strategy_profit is not None else None
            benchmark_return = benchmark_profit / config.starting_capital if benchmark_profit is not None else None
            excess = (100 * (strategy_return - benchmark_return)
                      if strategy_return is not None and benchmark_return is not None else None)

            completed_rows = [row for row in model_trades if row["status"] == "completed"]
            wins = sum(row["net_profit_loss"] > 1e-12 for row in completed_rows)
            losses = sum(row["net_profit_loss"] < -1e-12 for row in completed_rows)
            break_even = len(completed_rows) - wins - losses
            total_costs = sum(
                float(row[key]) for row in model_trades for key in ("entry_cost", "exit_cost")
                if pd.notna(row.get(key))
            )
            benchmark_costs = benchmark_summary["total_transaction_costs"]
            positive = strategy_return > 0 if strategy_return is not None else None
            outperform = excess > 0 if excess is not None else None
            scored_dates = group_rows.loc[group_rows.scoring_eligible, "target_date"]
            pending_outcomes, missing_outcomes, unknown_outcomes = _outcome_status_counts(
                group_rows, schedule, config,
            )
            summaries.append({
                "model": model, "role": "primary" if model == models[0] else "comparison",
                "source_type": source_type, "run_id": config.run_id,
                "run_label": config.run_label,
                "configuration_version": config.configuration_version,
                "code_revision": config.code_revision,
                "data_cutoff_at": config.data_cutoff_at,
                "start_date": start, "end_date": end,
                "completed_sessions": len(evaluation_days),
                "scored_start_date": min(scored_dates) if len(scored_dates) else None,
                "scored_end_date": max(scored_dates) if len(scored_dates) else None,
                "starting_capital": config.starting_capital,
                "allocations": dict(config.allocations),
                "transaction_cost_rate_per_side": config.transaction_cost_rate,
                "slippage_rate_per_side": config.slippage_rate,
                "run_timestamp": config.run_timestamp,
                "model_versions": tuple(group_rows.model_version.dropna().astype(str).unique()),
                "snapshot_ids": tuple(group_rows.snapshot_id.dropna().astype(str).unique()),
                "data_sources": tuple(sorted({f"{snapshot.rows.source}/{snapshot.rows.feed}"
                                              for snapshot in snapshot_list})),
                "data_frequency": "1Day",
                "sample_size": len(group_rows),
                "eligible_predictions": int(group_rows.timing_eligible.sum()),
                "scored_predictions": score["scored_predictions"],
                "correct_predictions": score["correct_predictions"],
                "incorrect_predictions": score["scored_predictions"] - score["correct_predictions"],
                "directional_accuracy": score["directional_accuracy"],
                "timing_eligible_predictions": int(group_rows.timing_eligible.sum()),
                "unscored_predictions": int((~group_rows.scoring_eligible).sum()),
                "missing_predictions": len(missing_by_group[(model, source_type)]),
                "pending_outcomes": pending_outcomes,
                "missing_outcomes": missing_outcomes,
                "unknown_outcomes": unknown_outcomes,
                "completed_trades": len(completed_rows), "winning_trades": wins,
                "losing_trades": losses, "break_even_trades": break_even,
                "trade_win_rate": wins / len(completed_rows) if completed_rows else None,
                "strategy_transaction_costs": total_costs,
                "benchmark_transaction_costs": benchmark_costs,
                "total_transaction_costs": total_costs + benchmark_costs,
                "strategy_ending_value": strategy_ending,
                "strategy_net_profit_loss": strategy_profit, "strategy_net_return": strategy_return,
                "strategy_gross_return": None,
                "benchmark_ending_value": benchmark_ending,
                "benchmark_net_profit_loss": benchmark_profit, "benchmark_net_return": benchmark_return,
                "excess_return_percentage_points": excess,
                "maximum_drawdown": None,
                "positive_return_condition": positive,
                "benchmark_outperformance_condition": outperform,
                "overall_result": bool(positive and outperform) if positive is not None and outperform is not None else None,
                "complete": complete,
            })

    for exclusion in exclusions:
        exclusion.update(_run_metadata(config))

    result_predictions = prediction_records.reindex(columns=PREDICTION_COLUMNS)
    exclusions_frame = pd.DataFrame(exclusions)
    low_confidence = _confidence_breakdown(result_predictions)
    return ProfitabilityResult(
        summary=pd.DataFrame(summaries), prediction_records=result_predictions,
        trade_ledger=pd.DataFrame(trades), daily_portfolio=pd.DataFrame(daily_rows),
        benchmark_daily=pd.DataFrame(benchmark_rows),
        benchmark_performance=pd.DataFrame(benchmark_summaries), exclusions=exclusions_frame,
        low_confidence=low_confidence,
        complete=bool(summaries) and all(row["complete"] for row in summaries),
        incomplete_reasons=tuple(dict.fromkeys(incomplete_reasons)),
    )


def _normalize_predictions(predictions: pd.DataFrame) -> pd.DataFrame:
    """Normalize replay and optimization columns without changing model calls."""
    if not isinstance(predictions, pd.DataFrame):
        raise TypeError("Predictions must be a pandas DataFrame.")
    frame = predictions.copy()
    if "model" not in frame and "method" in frame:
        frame = frame.rename(columns={"method": "model"})
    required = {"ticker", "target_date", "model", "predicted_up"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Prediction output is missing required columns: {', '.join(sorted(missing))}.")
    if "origin_date" not in frame:
        frame["origin_date"] = pd.NA
    for name in ("actual_up", "probability_up", "threshold", "issued_at", "fit_cutoff",
                 "selection_cutoff", "snapshot_id", "source_type", "model_version", "policy"):
        if name not in frame:
            frame[name] = pd.NA
    if "threshold" in predictions.columns and "decision_threshold" in predictions.columns:
        frame["threshold"] = frame.threshold.fillna(frame.decision_threshold)
    elif "threshold" not in predictions.columns and "decision_threshold" in predictions.columns:
        frame["threshold"] = frame.decision_threshold

    frame["ticker"] = frame.ticker.astype("string").str.strip().str.upper()
    frame["model"] = frame.model.astype("string").str.strip()
    frame["target_date"] = frame.target_date.map(_as_date)
    frame["origin_date"] = frame.origin_date.map(_as_optional_date)
    frame["fit_cutoff"] = frame.fit_cutoff.map(_as_optional_date)
    frame["selection_cutoff"] = frame.selection_cutoff.map(_as_optional_date)
    if frame[["ticker", "model"]].isna().any().any() or frame.target_date.isna().any():
        raise ValueError("Prediction ticker, model, and target date must be present.")
    for value in frame.predicted_up:
        if pd.isna(value) or not isinstance(value, (bool,)) and value not in (0, 1):
            raise ValueError("Every prediction must contain an existing Boolean predicted_up signal.")
    frame["predicted_up"] = frame.predicted_up.astype(bool)
    for value in frame.actual_up.dropna():
        if not isinstance(value, (bool,)) and value not in (0, 1):
            raise ValueError("actual_up must contain Boolean values or missing outcomes.")
    if frame.probability_up.notna().any():
        probabilities = pd.to_numeric(frame.probability_up, errors="coerce")
        invalid = probabilities.notna() & (~probabilities.between(0, 1))
        if invalid.any() or (frame.probability_up.notna() & probabilities.isna()).any():
            raise ValueError("Prediction probabilities must be finite values between zero and one.")
        frame["probability_up"] = probabilities
    frame["source_type"] = frame.apply(_source_type, axis=1)
    return frame


def _source_type(row: pd.Series) -> str:
    value = row.source_type
    if pd.notna(value) and str(value).strip():
        normalized = str(value).strip().lower().replace(" ", "_")
        if normalized in {"live", "issued", "live_issued_forecast", LIVE_SOURCE}:
            return LIVE_SOURCE
        if normalized in {"replay", "historical", "reconstruction", REPLAY_SOURCE}:
            return REPLAY_SOURCE
        return normalized
    return LIVE_SOURCE if pd.notna(row.issued_at) else REPLAY_SOURCE


def _as_date(value: Any) -> date | None:
    if pd.isna(value):
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    parsed = pd.Timestamp(value)
    return parsed.date() if not pd.isna(parsed) else None


def _as_optional_date(value: Any) -> date | None:
    return _as_date(value)


def _evaluation_dates(frame: pd.DataFrame, config: ProfitabilityConfig) -> tuple[date, date]:
    available = frame.target_date.dropna()
    if available.empty and (config.start_date is None or config.end_date is None):
        raise ValueError("Provide evaluation dates when predictions contain no target dates.")
    start = config.start_date or min(available)
    end = config.end_date or max(available)
    if start > end:
        raise ValueError("Start date must be on or before end date.")
    return start, end


def _snapshot_list(snapshots: Mapping[str, MarketSnapshot] | Iterable[MarketSnapshot]) -> list[MarketSnapshot]:
    values = list(snapshots.values()) if isinstance(snapshots, Mapping) else list(snapshots)
    if not values:
        raise ValueError("At least one market snapshot is required.")
    if any(not isinstance(snapshot, MarketSnapshot) for snapshot in values):
        raise TypeError("Snapshots must contain MarketSnapshot objects.")
    return values


def _build_price_book(snapshots: list[MarketSnapshot], traded_symbols: set[str]) -> _PriceBook:
    """Validate and index raw bars and split events by ticker and date."""
    bars: dict[tuple[str, date], Bar] = {}
    raw_bars: dict[tuple[str, date], Bar] = {}
    invalid: dict[tuple[str, date], str] = {}
    splits: dict[str, Split] = {}
    for snapshot in snapshots:
        for bar in snapshot.rows.bars:
            key = (bar.symbol.strip().upper(), bar.session)
            # A stock snapshot also carries SPY. It is context, not a holding,
            # and the same SPY bars can appear in several snapshots.
            if key[0] not in traded_symbols:
                continue
            if key in bars or key in invalid:
                raise ValueError(f"Duplicate market bar for {key[0]} on {key[1]}.")
            raw_bars[key] = bar
            reason = _bar_problem(bar)
            if reason:
                invalid[key] = reason
            else:
                bars[key] = bar
        for split in snapshot.rows.splits:
            if split.symbol.strip().upper() not in traded_symbols:
                continue
            if not isfinite(float(split.ratio)) or split.ratio <= 0:
                raise ValueError(f"Invalid split ratio for {split.symbol} on {split.session}.")
            if split.id in splits and splits[split.id] != split:
                raise ValueError(f"Conflicting split records for {split.id}.")
            splits[split.id] = split
    return _PriceBook(bars, raw_bars, invalid, tuple(splits.values()))


def _bar_problem(bar: Bar) -> str | None:
    values = (bar.open, bar.high, bar.low, bar.close)
    if any(not isfinite(float(value)) or float(value) <= 0 for value in values):
        return "invalid_price"
    opening, high, low, close = map(float, values)
    if high < low or not low <= opening <= high or not low <= close <= high:
        return "invalid_ohlc_order"
    if not isinstance(bar.volume, int) or bar.volume < 0:
        return "invalid_volume"
    return None


def _has_usable_open(bar: Bar) -> bool:
    """Return whether a bar has a finite, positive opening price."""
    return isfinite(float(bar.open)) and float(bar.open) > 0


def _resolve_models(available: Iterable[str], config: ProfitabilityConfig) -> tuple[str, str]:
    names = set(map(str, available))

    def resolve(requested: str, role: str) -> str:
        if requested in names:
            return requested
        available_names = ", ".join(sorted(names)) if names else "(none)"
        raise ValueError(
            f"Configured {role} model {requested!r} is unavailable. "
            f"Available models: {available_names}. Configure the exact prediction model identifier."
        )

    primary = resolve(config.primary_model, "primary")
    comparison = resolve(config.comparison_model, "comparison")
    if primary == comparison:
        raise ValueError("Primary and comparison model identifiers must be distinct.")
    return primary, comparison


def _resolve_model_subset(available: Iterable[str], requested: Iterable[str]) -> tuple[str, ...]:
    """Resolve exact model IDs for a deliberately isolated model calculation."""
    names = set(map(str, available))
    models = tuple(dict.fromkeys(map(str, requested)))
    if not models:
        raise ValueError("At least one exact model identifier is required.")
    missing = [model for model in models if model not in names]
    if missing:
        available_names = ", ".join(sorted(names)) if names else "(none)"
        raise ValueError(
            f"Configured model identifier(s) unavailable: {', '.join(missing)}. "
            f"Available models: {available_names}. Configure the exact prediction model identifier."
        )
    return models


def _reject_duplicate_predictions(frame: pd.DataFrame) -> None:
    duplicate = frame.duplicated(["ticker", "target_date", "model", "source_type"], keep=False)
    if duplicate.any():
        row = frame.loc[duplicate, ["ticker", "target_date", "model", "source_type"]].iloc[0]
        raise ValueError(
            f"Duplicate prediction for {row.ticker} {row.target_date} {row.model} "
            f"from {row.source_type}."
        )


def _prepare_predictions(frame: pd.DataFrame, schedule: pd.DataFrame, prices: _PriceBook,
                         config: ProfitabilityConfig) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    records: list[dict[str, Any]] = []
    exclusions: list[dict[str, Any]] = []
    opens = {day: row.opens_at.to_pydatetime() for day, row in schedule.iterrows()}
    available_at = {day: row.available_at.to_pydatetime() for day, row in schedule.iterrows()}

    for _, row in frame.iterrows():
        record = row.to_dict()
        ticker, target, model = str(row.ticker), row.target_date, str(row.model)
        reasons: list[str] = []
        target_open = opens.get(target)
        if target_open is None:
            reasons.append("target_not_exchange_session")
            time_eligible = False
        else:
            time_eligible, timing_reason = _timing_eligibility(row, target, target_open,
                                                               available_at)
            if timing_reason:
                reasons.append(timing_reason)

        outcome_known = pd.notna(row.actual_up)
        scoring_eligible = time_eligible and outcome_known
        if not outcome_known:
            reasons.append("outcome_unavailable")
        bar_key = (ticker, target)
        bar = prices.bars.get(bar_key)
        invalid_bar = prices.invalid.get(bar_key)
        trade_eligible = time_eligible
        if not time_eligible:
            trade_eligible = False
        elif bool(row.predicted_up):
            if invalid_bar:
                # An unusable bar could hide an unavailable exit after a valid
                # entry. Refuse the trade and invalidate the return summary.
                trade_eligible = False
                reasons.append(invalid_bar)
            elif bar is None:
                trade_eligible = False
                reasons.append("missing_entry_price")
            else:
                # A same-session strategy trade needs both the entry and exit.
                trade_eligible = True
        # A Not Up signal stays in cash and does not require a stock fill price.

        threshold = _threshold_for(row, config)
        probability = row.probability_up
        low_confidence: Any = pd.NA
        if pd.notna(threshold) and pd.notna(probability):
            distance = abs(float(probability) - float(threshold))
            # Decimal confidence boundaries can land a few binary floating
            # point units outside (for example, 0.50 - 0.55). Permit only a
            # tiny numerical tolerance; the prediction and threshold stay intact.
            low_confidence = (
                distance <= config.confidence_band
                or isclose(distance, config.confidence_band, rel_tol=0.0, abs_tol=1e-12)
            )
        correct: Any = pd.NA
        if outcome_known:
            correct = bool(row.predicted_up) == bool(row.actual_up)

        record.update({
            "threshold": threshold, "low_confidence": low_confidence, "correct": correct,
            **_run_metadata(config),
            "scoring_eligible": scoring_eligible, "timing_eligible": time_eligible,
            "trading_eligible": trade_eligible,
            "target_open": float(bar.open) if bar is not None else pd.NA,
            "target_close": float(bar.close) if bar is not None else pd.NA,
            "exclusion_reason": ";".join(dict.fromkeys(reasons)) or pd.NA,
        })
        records.append(record)
        for reason in dict.fromkeys(reasons):
            exclusions.append(_exclusion(ticker, target, model, reason, row.source_type))

    return pd.DataFrame(records), exclusions


def _timing_eligibility(row: pd.Series, target: date, target_open: datetime,
                        available_at: Mapping[date, datetime]) -> tuple[bool, str | None]:
    """Check live issue time or replay cutoffs against the exchange schedule."""
    source = str(row.source_type)
    if source == LIVE_SOURCE:
        issued_at = row.issued_at
        if pd.isna(issued_at):
            return False, "live_issuance_timestamp_missing"
        try:
            issued = utc_time(pd.Timestamp(issued_at).to_pydatetime())
        except (TypeError, ValueError):
            return False, "live_issuance_timestamp_invalid"
        if issued >= target_open:
            return False, "issued_at_or_after_target_open"
        origin = row.origin_date
        if origin is None or pd.isna(origin):
            return False, "live_origin_missing"
        origin_available = available_at.get(origin)
        if origin_available is None:
            return False, "live_origin_not_exchange_session"
        if origin_available > issued:
            return False, "live_origin_data_not_available_at_issuance"
        if list(sessions(origin, target).index) != [origin, target]:
            return False, "live_target_not_next_exchange_session"
        if (pd.isna(row.fit_cutoff) or pd.isna(row.selection_cutoff) or
                row.fit_cutoff > origin or row.selection_cutoff > origin):
            return False, "live_model_cutoff_missing_or_after_origin"
        return True, None

    if source != REPLAY_SOURCE:
        return False, "unknown_prediction_source"
    origin = row.origin_date
    fit_cutoff = row.fit_cutoff
    selection_cutoff = row.selection_cutoff
    if origin is None or pd.isna(origin):
        return False, "historical_origin_missing"
    if fit_cutoff is None or pd.isna(fit_cutoff):
        return False, "historical_fit_cutoff_missing"
    if selection_cutoff is None or pd.isna(selection_cutoff):
        return False, "historical_selection_cutoff_missing"
    if fit_cutoff > origin or selection_cutoff > origin or fit_cutoff >= target or selection_cutoff >= target:
        return False, "historical_model_cutoff_after_origin"
    if origin not in available_at:
        # Include the adjacent session only; signals are for the next session.
        return False, "historical_origin_not_exchange_session"
    if list(sessions(origin, target).index) != [origin, target]:
        return False, "historical_target_not_next_exchange_session"
    if origin >= target or available_at[origin] >= target_open:
        return False, "historical_information_not_available_before_open"
    return True, None


def _threshold_for(row: pd.Series, config: ProfitabilityConfig) -> float | Any:
    existing = row.threshold
    if pd.notna(existing):
        value = float(existing)
    else:
        value = config.model_thresholds.get((str(row.ticker), str(row.model)), pd.NA)
    if pd.notna(value) and (not isfinite(float(value)) or not 0 <= float(value) <= 1):
        raise ValueError(f"Invalid threshold for {row.ticker} {row.model}.")
    return value


def _missing_prediction_exclusions(records: pd.DataFrame, models: tuple[str, ...],
                                    source_type: str, days: tuple[date, ...],
                                    allocations: Mapping[str, float]) -> list[dict[str, Any]]:
    present = {(str(row.ticker), row.target_date, str(row.model), str(row.source_type))
               for _, row in records.iterrows()}
    missing = []
    for ticker in allocations:
        for target in days:
            for model in models:
                if (ticker, target, model, source_type) not in present:
                    missing.append(_exclusion(ticker, target, model, "prediction_missing", source_type))
    return missing


def _exclusion(ticker: str, target: date, model: str, reason: str, source: Any) -> dict[str, Any]:
    return {"ticker": ticker, "target_date": target, "model": model,
            "source_type": source, "reason": reason}


def _run_metadata(config: ProfitabilityConfig) -> dict[str, Any]:
    """Return run identifiers shared by all records in a result."""
    return {
        "run_id": config.run_id,
        "run_label": config.run_label,
        "configuration_version": config.configuration_version,
        "code_revision": config.code_revision,
        "run_timestamp": config.run_timestamp,
        "data_cutoff_at": config.data_cutoff_at,
    }


def _outcome_status_counts(rows: pd.DataFrame, schedule: pd.DataFrame,
                           config: ProfitabilityConfig) -> tuple[int | None, int | None, int]:
    """Separate pending from missing labels when an as-of timestamp is known."""
    unknown = rows.loc[rows.actual_up.isna()]
    if unknown.empty:
        return 0, 0, 0
    cutoff = config.data_cutoff_at or config.run_timestamp
    if cutoff is None:
        return None, None, len(unknown)
    cutoff_utc = utc_time(cutoff)
    pending = missing = 0
    for target in unknown.target_date:
        if target not in schedule.index:
            return None, None, len(unknown)
        available_at = schedule.loc[target, "available_at"].to_pydatetime()
        if cutoff_utc < available_at:
            pending += 1
        else:
            missing += 1
    return pending, missing, len(unknown)


def _directional_score(rows: pd.DataFrame) -> dict[str, Any]:
    correct = scored = 0
    by_ticker = rows.loc[rows.scoring_eligible].groupby("ticker", sort=False)
    for _, group in by_ticker:
        score = summarize(group, eligible_sessions=len(group))
        scored += score.samples
        correct += sum(score.confusion_matrix[index][index] for index in (0, 1))
    return {"scored_predictions": scored, "correct_predictions": correct,
            "directional_accuracy": correct / scored if scored else None}


def _confidence_breakdown(rows: pd.DataFrame) -> pd.DataFrame:
    """Summarize scored results for low, ordinary, and unknown confidence."""
    breakdown: list[dict[str, Any]] = []
    for (ticker, model, source_type), group in rows.groupby(
        ["ticker", "model", "source_type"], sort=False,
    ):
        categories = (
            ("low", group.low_confidence.eq(True)),
            ("not_low", group.low_confidence.eq(False)),
            ("threshold_unavailable", group.low_confidence.isna()),
        )
        for label, mask in categories:
            selected = group.loc[mask.fillna(False)]
            scored = selected.loc[selected.scoring_eligible]
            count = len(scored)
            correct = int(scored.correct.eq(True).sum())
            breakdown.append({
                "ticker": ticker, "model": model, "source_type": source_type,
                "confidence_group": label,
                "prediction_count": len(selected), "scored_predictions": count,
                "correct_predictions": correct,
                "directional_accuracy": correct / count if count else None,
            })
    return pd.DataFrame(breakdown, columns=(
        "ticker", "model", "source_type", "confidence_group", "prediction_count",
        "scored_predictions", "correct_predictions", "directional_accuracy",
    ))


def _simulate_strategy(rows: pd.DataFrame, prices: _PriceBook, schedule: pd.DataFrame,
                       config: ProfitabilityConfig, model: str, source_type: str
                       ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool, list[str]]:
    """Simulate one model's independent cash accounts and intraday trades."""
    trades: list[dict[str, Any]] = []
    daily: list[dict[str, Any]] = []
    reasons: list[str] = []
    complete = True
    signals = {(str(row.ticker), row.target_date): row for _, row in rows.iterrows()}
    cash = dict(config.allocations)
    unresolved_tickers: set[str] = set()
    start_value = config.starting_capital
    value_known = True

    for day in schedule.index:
        beginning = start_value if not daily else daily[-1]["ending_value"]
        daily_costs = 0.0
        for ticker, allocation in config.allocations.items():
            signal = signals.get((ticker, day))
            if signal is None or not bool(signal.timing_eligible) or not bool(signal.predicted_up):
                continue
            if ticker in unresolved_tickers:
                continue
            bar_key = (ticker, day)
            bar = prices.bars.get(bar_key)
            invalid = prices.invalid.get(bar_key)
            if invalid:
                raw_bar = prices.raw_bars.get(bar_key)
                if raw_bar is not None and not _has_usable_open(raw_bar):
                    # No shares could have been purchased. Per the approved
                    # missing-entry policy, leave this stock allocation in cash.
                    continue
                if raw_bar is not None and _has_usable_open(raw_bar):
                    # The entry could execute, but the close cannot resolve the
                    # position because the bar failed validation. Lock this
                    # subaccount so later calls cannot reuse its stale
                    # pre-entry cash balance.
                    before = cash[ticker]
                    rate = config.cost_rate_per_side
                    shares = before / (float(raw_bar.open) * (1 + rate))
                    entry_gross = shares * float(raw_bar.open)
                    entry_cost = entry_gross * rate
                    daily_costs += entry_cost
                    unresolved_tickers.add(ticker)
                    complete = False
                    reasons.append(f"{ticker} {day}: required_exit_price_missing_or_invalid")
                    value_known = False
                    trades.append({
                        "ticker": ticker, "origin_date": signal.origin_date,
                        "target_date": day, "model": model, "source_type": source_type,
                        "predicted_up": True, "probability_up": signal.probability_up,
                        "threshold": signal.threshold, "low_confidence": signal.low_confidence,
                        "actual_up": signal.actual_up, "correct": signal.correct,
                        "run_id": config.run_id, "run_label": config.run_label,
                        "configuration_version": config.configuration_version,
                        "code_revision": config.code_revision,
                        "run_timestamp": config.run_timestamp,
                        "data_cutoff_at": config.data_cutoff_at,
                        "open": float(raw_bar.open), "close": pd.NA, "shares": shares,
                        "entry_gross": entry_gross, "entry_cost": entry_cost,
                        "exit_gross": pd.NA, "exit_cost": pd.NA,
                        "cash_before": before, "cash_after": pd.NA,
                        "net_profit_loss": pd.NA, "status": "incomplete_exit",
                    })
                    continue
                complete = False
                reasons.append(f"{ticker} {day}: {invalid}")
                value_known = False
                continue
            if bar is None:
                # A missing entry was explicitly assigned to cash by the config.
                continue
            if not isfinite(float(bar.open)) or bar.open <= 0:
                continue
            before = cash[ticker]
            rate = config.cost_rate_per_side
            shares = before / (float(bar.open) * (1 + rate))
            entry_gross = shares * float(bar.open)
            entry_cost = entry_gross * rate
            exit_gross = shares * float(bar.close)
            exit_cost = exit_gross * rate
            after = exit_gross - exit_cost
            pnl = after - before
            cash[ticker] = after
            daily_costs += entry_cost + exit_cost
            trades.append({
                "ticker": ticker, "origin_date": signal.origin_date, "target_date": day,
                "model": model, "source_type": signal.source_type,
                "predicted_up": True, "probability_up": signal.probability_up,
                "threshold": signal.threshold, "low_confidence": signal.low_confidence,
                "actual_up": signal.actual_up, "correct": signal.correct,
                "run_id": config.run_id, "run_label": config.run_label,
                "configuration_version": config.configuration_version,
                "code_revision": config.code_revision,
                "run_timestamp": config.run_timestamp, "data_cutoff_at": config.data_cutoff_at,
                "open": float(bar.open), "close": float(bar.close), "shares": shares,
                "entry_gross": entry_gross, "entry_cost": entry_cost,
                "exit_gross": exit_gross, "exit_cost": exit_cost,
                "cash_before": before, "cash_after": after, "net_profit_loss": pnl,
                "status": "completed",
            })

        ending = sum(cash.values()) if value_known else None
        daily_return = ending / beginning - 1 if ending is not None and beginning else None
        daily.append({
            "date": day, "model": model, "source_type": source_type,
            **_run_metadata(config), "beginning_value": beginning,
            "ending_value": ending, "daily_return": daily_return, "complete": value_known,
            "transaction_costs": daily_costs,
            **{f"{ticker}_cash": (pd.NA if ticker in unresolved_tickers else balance)
               for ticker, balance in cash.items()},
            **{f"{ticker}_value": (pd.NA if ticker in unresolved_tickers else balance)
               for ticker, balance in cash.items()},
            **{f"{ticker}_unresolved": ticker in unresolved_tickers
               for ticker in config.allocations},
        })
        if ending is not None:
            start_value = ending

    return trades, daily, complete, reasons


def _simulate_benchmark(prices: _PriceBook, schedule: pd.DataFrame,
                        config: ProfitabilityConfig, model: str, source_type: str
                        ) -> tuple[list[dict[str, Any]], dict[str, Any], bool, list[str]]:
    """Buy each stock once, adjust shares on splits, and liquidate at the end."""
    days = tuple(schedule.index)
    first, final = days[0], days[-1]
    shares: dict[str, float] = {}
    entry_costs: dict[str, float] = {}
    splits_by_day: dict[date, list[Split]] = {}
    for split in prices.splits:
        ticker = split.symbol.strip().upper()
        if ticker in config.allocations and first < split.session <= final:
            splits_by_day.setdefault(split.session, []).append(split)

    complete = True
    reasons: list[str] = []
    for ticker, allocation in config.allocations.items():
        bar = prices.bars.get((ticker, first))
        if bar is None or (ticker, first) in prices.invalid:
            complete = False
            reasons.append(f"{ticker} {first}: benchmark_entry_price_missing_or_invalid")
            continue
        rate = config.cost_rate_per_side
        quantity = allocation / (float(bar.open) * (1 + rate))
        shares[ticker] = quantity
        entry_costs[ticker] = quantity * float(bar.open) * rate

    rows: list[dict[str, Any]] = []
    prior_value = config.starting_capital
    total_costs = sum(entry_costs.values())
    ending_value: float | None = None
    for day in days:
        day_costs = sum(entry_costs.values()) if day == first else 0.0
        day_complete = complete and len(shares) == len(config.allocations)
        for split in splits_by_day.get(day, ()):
            if split.processed_on > split.session:
                complete = False
                day_complete = False
                reasons.append(f"{split.symbol} {day}: split_availability_after_effective_date")
            elif split.symbol.upper() in shares:
                shares[split.symbol.upper()] *= float(split.ratio)

        market_value = 0.0
        valued_symbols = 0
        ticker_values: dict[str, float] = {}
        for ticker in config.allocations:
            bar = prices.bars.get((ticker, day))
            invalid = prices.invalid.get((ticker, day))
            if ticker not in shares or bar is None or invalid:
                complete = False
                day_complete = False
                reasons.append(f"{ticker} {day}: benchmark_valuation_price_missing_or_invalid")
                continue
            market_value += shares[ticker] * float(bar.close)
            ticker_values[ticker] = shares[ticker] * float(bar.close)
            valued_symbols += 1

        valuation_complete = valued_symbols == len(config.allocations) and day_complete
        final_prices_available = (valued_symbols == len(config.allocations)
                                  and len(shares) == len(config.allocations))
        if day == final and final_prices_available:
            exit_costs = 0.0
            for ticker, quantity in shares.items():
                close = prices.bars[(ticker, day)].close
                cost = quantity * float(close) * config.cost_rate_per_side
                day_costs += cost
                total_costs += cost
                exit_costs += cost
                ticker_values[ticker] -= cost
            # Entry costs are already reflected in the affordable share count.
            ending_value = market_value - exit_costs if day_complete else None
            shares.clear()
        else:
            ending_value = market_value if valuation_complete else None
        daily_return = ending_value / prior_value - 1 if ending_value is not None and prior_value else None
        rows.append({
            "date": day, "model": model, "source_type": source_type,
            **_run_metadata(config), "beginning_value": prior_value,
            "ending_value": ending_value, "daily_return": daily_return,
            "complete": valuation_complete,
            "transaction_costs": day_costs,
            **{f"{ticker}_shares": shares.get(ticker, 0.0) for ticker in config.allocations},
            **{f"{ticker}_value": ticker_values.get(ticker) for ticker in config.allocations},
        })
        if ending_value is not None:
            prior_value = ending_value

    if not complete:
        ending_value = None
    profit = ending_value - config.starting_capital if ending_value is not None else None
    performance = {
        "model": model, "source_type": source_type, **_run_metadata(config),
        "start_date": first, "end_date": final,
        "starting_capital": config.starting_capital, "ending_value": ending_value,
        "net_profit_loss": profit,
        "net_return": profit / config.starting_capital if profit is not None else None,
        "total_transaction_costs": total_costs,
        "complete": complete, "incomplete_reasons": ";".join(dict.fromkeys(reasons)),
    }
    return rows, performance, complete, reasons
