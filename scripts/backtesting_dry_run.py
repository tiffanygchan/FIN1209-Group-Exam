"""Run a reproducible, synthetic portfolio dry run through QuantSight's module.

This script creates no market-data requests and fits no prediction models.
Every generated price, probability, and prediction is a synthetic fixture.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import hashlib
import platform
import random
from math import isclose
from pathlib import Path
import subprocess
import sys
from typing import Any

import pandas as pd

from quantsight.data import MarketSnapshot
from quantsight.profitability import ProfitabilityConfig, ProfitabilityResult, run_profitability
from quantsight.provider import Bar, MarketRows
from quantsight.sessions import sessions


RUN_LABEL = "SYNTHETIC DRY RUN — NOT OFFICIAL EVALUATION RESULTS"
SEED = 12092026
STARTING_CAPITAL = 10_000.0
TICKERS = ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")
MODEL_NAMES = ("optimized_logistic_regression", "random_forest")
TARGET_START = date(2025, 1, 2)
CALENDAR_LOOKBACK = date(2024, 12, 20)
CALENDAR_END = date(2025, 2, 10)
RUN_TIMESTAMP = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
SNAPSHOT_ID = "synthetic-fixture-seed-12092026-v1"
OUTPUT_DIRECTORY = "outputs/backtesting-dry-run"
CONFIGURATION_VERSION = "issue4-approved-dry-run-v1"
OUTPUT_REFERENCE = OUTPUT_DIRECTORY
SOURCE_TYPE = "historical_reconstruction"
RUN_ID = "issue4-synthetic-seed-12092026-v1"

OUTPUTS = {
    "synthetic_prices.csv": ("synthetic_prices", ("ticker", "session", "open", "high", "low", "close", "volume", "data_label")),
    "synthetic_predictions.csv": ("synthetic_predictions", ("ticker", "origin_date", "target_date", "model", "predicted_up", "probability_up", "threshold", "actual_up", "source_type", "snapshot_id", "model_version", "data_label")),
    "prediction_ledger.csv": ("prediction_records", ("ticker", "origin_date", "target_date", "model", "predicted_up", "probability_up", "threshold", "low_confidence", "actual_up", "correct", "source_type", "issued_at", "fit_cutoff", "selection_cutoff", "snapshot_id", "model_version", "policy", "run_id", "configuration_version", "code_revision", "run_timestamp", "data_cutoff_at", "target_open", "target_close", "scoring_eligible", "timing_eligible", "trading_eligible", "exclusion_reason")),
    "trade_ledger.csv": ("trade_ledger", ("ticker", "origin_date", "target_date", "model", "source_type", "predicted_up", "probability_up", "threshold", "low_confidence", "actual_up", "correct", "run_id", "configuration_version", "code_revision", "run_timestamp", "data_cutoff_at", "open", "close", "shares", "entry_gross", "entry_cost", "exit_gross", "exit_cost", "cash_before", "cash_after", "net_profit_loss", "status")),
    "daily_portfolio.csv": ("daily_portfolio", ("date", "model", "source_type", "run_id", "configuration_version", "code_revision", "run_timestamp", "data_cutoff_at", "beginning_value", "ending_value", "daily_return", "complete", "transaction_costs")),
    "benchmark_daily.csv": ("benchmark_daily", ("date", "model", "source_type", "run_id", "configuration_version", "code_revision", "run_timestamp", "data_cutoff_at", "beginning_value", "ending_value", "daily_return", "complete", "transaction_costs")),
    "benchmark_performance.csv": ("benchmark_performance", ("model", "source_type", "run_id", "configuration_version", "code_revision", "run_timestamp", "data_cutoff_at", "start_date", "end_date", "starting_capital", "ending_value", "net_profit_loss", "net_return", "total_transaction_costs", "complete", "incomplete_reasons")),
    "exclusions.csv": ("exclusions", ("ticker", "target_date", "model", "source_type", "reason", "run_id", "run_label", "configuration_version", "code_revision", "run_timestamp", "data_cutoff_at")),
    "low_confidence.csv": ("low_confidence", ("ticker", "model", "source_type", "confidence_group", "prediction_count", "scored_predictions", "correct_predictions", "directional_accuracy")),
    "summary_scorecard.csv": ("summary", ("role", "model", "source_type", "run_id", "configuration_version", "code_revision", "data_cutoff_at", "start_date", "end_date", "completed_sessions", "scored_start_date", "scored_end_date", "starting_capital", "allocations", "transaction_cost_rate_per_side", "slippage_rate_per_side", "run_timestamp", "model_versions", "snapshot_ids", "data_sources", "data_frequency", "sample_size", "eligible_predictions", "scored_predictions", "correct_predictions", "incorrect_predictions", "directional_accuracy", "timing_eligible_predictions", "unscored_predictions", "missing_predictions", "pending_outcomes", "missing_outcomes", "unknown_outcomes", "completed_trades", "winning_trades", "losing_trades", "break_even_trades", "trade_win_rate", "strategy_transaction_costs", "benchmark_transaction_costs", "total_transaction_costs", "strategy_ending_value", "strategy_net_profit_loss", "strategy_gross_return", "strategy_net_return", "benchmark_ending_value", "benchmark_net_profit_loss", "benchmark_net_return", "excess_return_percentage_points", "maximum_drawdown", "positive_return_condition", "benchmark_outperformance_condition", "overall_result", "complete")),
}


def _evaluation_sessions() -> tuple[list[date], list[date]]:
    """Return 21 exchange sessions and the preceding session for origin labels."""
    calendar = list(sessions(CALENDAR_LOOKBACK, CALENDAR_END).index)
    targets = [session for session in calendar if session >= TARGET_START][:21]
    if len(targets) != 21:
        raise RuntimeError("The synthetic fixture did not produce 21 exchange sessions.")
    first_position = calendar.index(targets[0])
    if first_position == 0:
        raise RuntimeError("The calendar needs one session before the evaluation period.")
    origins = [calendar[calendar.index(target) - 1] for target in targets]
    return targets, origins


def build_synthetic_inputs() -> tuple[pd.DataFrame, list[MarketSnapshot], list[dict[str, Any]]]:
    """Create deterministic, independent synthetic prices and prediction calls."""
    target_dates, origin_dates = _evaluation_sessions()
    rng = random.Random(SEED)
    initial_prices = {"AAPL": 220.0, "MSFT": 410.0, "NVDA": 135.0, "AMZN": 190.0, "TSLA": 390.0}
    prediction_rows: list[dict[str, Any]] = []
    price_rows: list[dict[str, Any]] = []
    snapshots: list[MarketSnapshot] = []

    for ticker in TICKERS:
        previous_close = initial_prices[ticker]
        bars: list[Bar] = []
        for target in target_dates:
            opening = previous_close * (1 + rng.uniform(-0.008, 0.008))
            closing = opening * (1 + rng.uniform(-0.025, 0.025))
            high = max(opening, closing) * 1.002
            low = min(opening, closing) * 0.998
            volume = rng.randint(1_000_000, 50_000_000)
            bar = Bar(ticker, target, opening, high, low, closing, volume)
            bars.append(bar)
            price_rows.append({
                "ticker": ticker, "session": target, "open": opening, "high": high,
                "low": low, "close": closing, "volume": volume, "data_label": RUN_LABEL,
            })
            previous_close = closing

        snapshot = MarketSnapshot(
            ticker=ticker,
            start=target_dates[0],
            end=target_dates[-1],
            as_of=RUN_TIMESTAMP,
            rows=MarketRows(tuple(bars), source="SyntheticFixture", feed=f"seed-{SEED}"),
            snapshot_id=f"{SNAPSHOT_ID}-{ticker}",
            fetched_at=RUN_TIMESTAMP,
            latest_available_dates={ticker: target_dates[-1]},
            missing_sessions={},
        )
        snapshots.append(snapshot)

        prior_close = initial_prices[ticker]
        for index, (target, origin) in enumerate(zip(target_dates, origin_dates, strict=True)):
            actual_up = bars[index].close > prior_close
            prior_close = bars[index].close
            for model in MODEL_NAMES:
                probability = rng.random()
                predicted_up = bool(rng.getrandbits(1))
                prediction_rows.append({
                    "ticker": ticker,
                    "origin_date": origin,
                    "target_date": target,
                    "model": model,
                    "predicted_up": predicted_up,
                    "probability_up": probability,
                    # Production thresholds are not asserted for synthetic calls.
                    "threshold": pd.NA,
                    "actual_up": actual_up,
                    "source_type": "historical_reconstruction",
                    "fit_cutoff": origin,
                    "selection_cutoff": origin,
                    "snapshot_id": f"{SNAPSHOT_ID}-{ticker}",
                    "model_version": "synthetic-independent-random-signal-v1",
                    "policy": "synthetic-fixture-only; no model fitted",
                    "data_label": RUN_LABEL,
                })

    return pd.DataFrame(prediction_rows), snapshots, price_rows


def _make_config(start: date, end: date) -> ProfitabilityConfig:
    """Build the documented dry-run portfolio settings."""
    return ProfitabilityConfig(
        starting_capital=STARTING_CAPITAL,
        allocations={ticker: STARTING_CAPITAL / len(TICKERS) for ticker in TICKERS},
        transaction_cost_rate=0.001,
        slippage_rate=0.0,
        confidence_band=0.05,
        primary_model=MODEL_NAMES[0],
        comparison_model=MODEL_NAMES[1],
        start_date=start,
        end_date=end,
        run_timestamp=RUN_TIMESTAMP,
        run_id=RUN_ID,
        run_label=RUN_LABEL,
        configuration_version=CONFIGURATION_VERSION,
        code_revision=_git_revision(),
    )


def _git_revision() -> str | None:
    """Return the current commit ID without changing repository state."""
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True,
            text=True, cwd=Path(__file__).resolve().parents[1],
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _working_tree_dirty() -> bool | None:
    """Report whether the working tree contains changes."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"], check=True, capture_output=True,
            text=True, cwd=Path(__file__).resolve().parents[1],
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return bool(result.stdout.strip())


def _sha256(path: Path) -> str:
    """Calculate a file's SHA-256 checksum using standard-library tools."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _reconcile(result: ProfitabilityResult) -> dict[str, dict[str, Any]]:
    """Independently recompute scorecard totals from the returned ledgers."""
    checks: dict[str, dict[str, Any]] = {}
    if not result.complete:
        raise AssertionError(f"The synthetic portfolio is incomplete: {result.incomplete_reasons}")

    for _, score in result.summary.iterrows():
        model = score.model
        source_type = score.source_type
        predictions = result.prediction_records.loc[
            result.prediction_records.model.eq(model)
            & result.prediction_records.source_type.eq(source_type)
        ]
        scored = predictions.loc[predictions.scoring_eligible.astype(bool)]
        correct_count = int(scored.correct.astype(bool).sum())
        accuracy = correct_count / len(scored) if len(scored) else None
        trades = result.trade_ledger.loc[
            result.trade_ledger.model.eq(model)
            & result.trade_ledger.source_type.eq(source_type)
            & result.trade_ledger.status.eq("completed")
        ]
        wins = int((trades.net_profit_loss > 1e-12).sum())
        losses = int((trades.net_profit_loss < -1e-12).sum())
        break_even = len(trades) - wins - losses
        strategy_costs = float((trades.entry_cost + trades.exit_cost).sum())
        strategy_daily = result.daily_portfolio.loc[
            result.daily_portfolio.model.eq(model)
            & result.daily_portfolio.source_type.eq(source_type)
        ]
        strategy_daily_costs = float(strategy_daily.transaction_costs.sum())
        benchmark_daily = result.benchmark_daily.loc[
            result.benchmark_daily.model.eq(model)
            & result.benchmark_daily.source_type.eq(source_type)
        ]
        benchmark_daily_costs = float(benchmark_daily.transaction_costs.sum())
        benchmark_summary = result.benchmark_performance.loc[
            result.benchmark_performance.model.eq(model)
            & result.benchmark_performance.source_type.eq(source_type)
        ].iloc[0]

        assert len(scored) == int(score.scored_predictions)
        assert correct_count == int(score.correct_predictions)
        assert accuracy is not None and isclose(accuracy, float(score.directional_accuracy), abs_tol=1e-12)
        assert len(trades) == int(score.completed_trades)
        assert (wins, losses, break_even) == (
            int(score.winning_trades), int(score.losing_trades), int(score.break_even_trades)
        )
        assert isclose(strategy_costs, float(score.strategy_transaction_costs), abs_tol=1e-8)
        assert isclose(strategy_daily_costs, strategy_costs, abs_tol=1e-8)
        assert isclose(benchmark_daily_costs, float(score.benchmark_transaction_costs), abs_tol=1e-8)
        assert isclose(benchmark_daily_costs, float(benchmark_summary.total_transaction_costs), abs_tol=1e-8)
        assert isclose(float(strategy_daily.ending_value.iloc[-1]), float(score.strategy_ending_value), abs_tol=1e-8)
        assert isclose(float(benchmark_summary.ending_value), float(score.benchmark_ending_value), abs_tol=1e-8)

        strategy_return = float(score.strategy_ending_value) / STARTING_CAPITAL - 1
        benchmark_return = float(score.benchmark_ending_value) / STARTING_CAPITAL - 1
        assert isclose(strategy_return, float(score.strategy_net_return), abs_tol=1e-12)
        assert isclose(benchmark_return, float(score.benchmark_net_return), abs_tol=1e-12)
        assert isclose(100 * (strategy_return - benchmark_return),
                       float(score.excess_return_percentage_points), abs_tol=1e-10)
        checks[f"{model}/{source_type}"] = {
            "scored_predictions": len(scored),
            "correct_predictions": correct_count,
            "completed_trades": len(trades),
            "strategy_costs_from_trade_ledger": strategy_costs,
            "benchmark_costs_from_daily_ledger": benchmark_daily_costs,
            "strategy_ending_from_daily_ledger": float(strategy_daily.ending_value.iloc[-1]),
            "benchmark_ending_from_performance_record": float(benchmark_summary.ending_value),
            "returns_reconciled": True,
        }

    return checks


def _write_outputs(
    result: ProfitabilityResult,
    prediction_inputs: pd.DataFrame,
    price_inputs: list[dict[str, Any]],
    output_dir: Path,
    *,
    overwrite: bool,
) -> None:
    """Write labeled CSV outputs, refusing to replace prior files by default."""
    output_dir.mkdir(parents=True, exist_ok=True)
    existing = [path for path in output_dir.iterdir() if path.is_file()]
    if existing and not overwrite:
        names = ", ".join(path.name for path in existing)
        raise FileExistsError(
            f"Output files already exist in {output_dir}: {names}. "
            "Choose a new --output-dir or pass --overwrite to regenerate them."
        )

    frames: dict[str, pd.DataFrame] = {
        "synthetic_prices": pd.DataFrame(price_inputs),
        "synthetic_predictions": prediction_inputs,
        "prediction_records": result.prediction_records,
        "trade_ledger": result.trade_ledger,
        "daily_portfolio": result.daily_portfolio,
        "benchmark_daily": result.benchmark_daily,
        "benchmark_performance": result.benchmark_performance,
        "exclusions": result.exclusions,
        "low_confidence": result.low_confidence,
        "summary": result.summary,
    }
    for filename, (frame_name, columns) in OUTPUTS.items():
        frame = frames[frame_name].copy()
        output_columns = list(columns)
        if frame_name in {"daily_portfolio", "benchmark_daily"}:
            # Keep per-stock cash/share/value columns needed to audit each day.
            output_columns.extend(column for column in frame.columns if column not in output_columns)
        if frame_name == "benchmark_daily":
            final_date = result.summary.end_date.iloc[0]
            frame["liquidated_at_close"] = frame.date.eq(final_date)
            output_columns.append("liquidated_at_close")
        for column in output_columns:
            if column not in frame:
                frame[column] = pd.Series(dtype="object")
        frame = frame.reindex(columns=output_columns)
        if "run_label" in frame.columns:
            frame = frame.drop(columns="run_label")
        frame.insert(0, "run_label", RUN_LABEL)
        frame.to_csv(output_dir / filename, index=False, lineterminator="\n", float_format="%.12g")

    repo_root = Path(__file__).resolve().parents[1]
    script_path = Path(__file__).resolve()
    module_path = repo_root / "src" / "quantsight" / "profitability.py"
    output_files = sorted(
        path for path in output_dir.glob("*.csv")
        if path.name != "reproducibility_manifest.csv"
    )
    source_digest = hashlib.sha256(
        ("profitability.py=" + _sha256(module_path) + "\n"
         + "backtesting_dry_run.py=" + _sha256(script_path)).encode("utf-8")
    ).hexdigest()
    strategy_daily = result.daily_portfolio.loc[
        result.daily_portfolio.model.eq(MODEL_NAMES[0])
        & result.daily_portfolio.source_type.eq(SOURCE_TYPE)
    ]
    manifest = pd.DataFrame([{
        "run_label": RUN_LABEL,
        "run_id": RUN_ID,
        "source_type": SOURCE_TYPE,
        "configuration_version": CONFIGURATION_VERSION,
        "run_timestamp_utc": RUN_TIMESTAMP.isoformat(),
        "execution_timestamp_policy": "fixed fixture timestamp for byte reproducibility; not wall-clock invocation time",
        "seed": SEED,
        "evaluation_start": result.summary.start_date.iloc[0],
        "evaluation_end": result.summary.end_date.iloc[0],
        "session_count": len(strategy_daily),
        "starting_capital": STARTING_CAPITAL,
        "data_snapshot_reference": SNAPSHOT_ID,
        "code_revision": _git_revision(),
        "working_tree_dirty": _working_tree_dirty(),
        "source_files_sha256": source_digest,
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        # This is the canonical checked-in artifact location, not the physical
        # directory used by a temporary repeat run.
        "output_reference": f"canonical {OUTPUT_REFERENCE}",
        "output_sha256": ";".join(
            f"{path.name}:{_sha256(path)}" for path in output_files
        ),
        "strategy_gross_return_convention": "pending approval; not reported",
        "maximum_drawdown_convention": "pending approval; not reported",
    }])
    manifest.to_csv(
        output_dir / "reproducibility_manifest.csv", index=False,
        lineterminator="\n", float_format="%.12g",
    )


def run_dry_run(output_dir: Path, *, overwrite: bool = False) -> tuple[ProfitabilityResult, dict[str, dict[str, Any]]]:
    """Run the module, reconcile returned records, then save labeled CSVs."""
    predictions, snapshots, price_inputs = build_synthetic_inputs()
    target_dates, _ = _evaluation_sessions()
    config = _make_config(target_dates[0], target_dates[-1])
    result = run_profitability(predictions, snapshots, config)
    reconciliations = _reconcile(result)
    _write_outputs(result, predictions, price_inputs, output_dir, overwrite=overwrite)
    return result, reconciliations


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=RUN_LABEL)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path(__file__).resolve().parents[1] / OUTPUT_DIRECTORY,
        help="Directory for synthetic input and profitability CSV records.",
    )
    parser.add_argument(
        "--overwrite", action="store_true",
        help="Replace files in the selected output directory after checking it exists.",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    result, reconciliations = run_dry_run(args.output_dir, overwrite=args.overwrite)
    print(RUN_LABEL)
    print(f"Synthetic snapshot: {SNAPSHOT_ID}; seed: {SEED}")
    print(f"Sessions: {result.summary.start_date.iloc[0]} through {result.summary.end_date.iloc[0]} (21)")
    print(f"Scored predictions: {int(result.summary.scored_predictions.sum())} across both models")
    print(f"Exclusion records: {len(result.exclusions)}")
    print(f"CSV output directory: {args.output_dir.resolve()}")
    for _, row in result.summary.iterrows():
        print(
            f"{row.role} ({row.model}, {row.source_type}): scored={row.scored_predictions}, "
            f"accuracy={row.directional_accuracy:.6%}, trades={row.completed_trades}, "
            f"strategy ending=${row.strategy_ending_value:.6f}, "
            f"benchmark ending=${row.benchmark_ending_value:.6f}, "
            f"excess={row.excess_return_percentage_points:.6f} pp, "
            f"overall={row.overall_result}; "
            f"reconciled={reconciliations[f'{row.model}/{row.source_type}']['returns_reconciled']}"
        )


if __name__ == "__main__":
    main()
