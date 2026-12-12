from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import sqlite3

import pandas as pd
import pytest

from quantsight.data import _snapshot
from quantsight.sessions import completed_sessions, sessions
from scripts import backtesting_evaluation as runner


ORIGIN = date(2026, 11, 2)
DAY_A = date(2026, 11, 3)
DAY_B = date(2026, 11, 4)
SNAPSHOT_AS_OF = datetime(2026, 11, 5, 2, tzinfo=timezone.utc)
PRIMARY = "primary-approved-id"
COMPARISON = "comparison-approved-id"
TICKERS = ("AAA", "BBB")
MODELS = (PRIMARY, COMPARISON)


def _create_cache(path, *, missing=()):
    with sqlite3.connect(path) as connection:
        connection.executescript("""
            CREATE TABLE bars (
                symbol TEXT NOT NULL, session TEXT NOT NULL,
                open REAL NOT NULL, high REAL NOT NULL, low REAL NOT NULL,
                close REAL NOT NULL, volume INTEGER NOT NULL, fetched_at TEXT NOT NULL,
                PRIMARY KEY (symbol, session)
            );
            CREATE TABLE coverage (
                symbol TEXT NOT NULL, session TEXT NOT NULL, checked_at TEXT NOT NULL,
                PRIMARY KEY (symbol, session)
            );
            CREATE TABLE splits (
                id TEXT PRIMARY KEY, symbol TEXT NOT NULL, session TEXT NOT NULL,
                processed_on TEXT NOT NULL, ratio REAL NOT NULL
            );
        """)
        for ticker in (*TICKERS, "SPY"):
            for day in (ORIGIN, DAY_A, DAY_B):
                if (ticker, day) in missing:
                    continue
                base = 100.0 if ticker != "SPY" else 400.0
                close = base + {ORIGIN: -2.0, DAY_A: 0.0, DAY_B: 1.0}[day]
                connection.execute(
                    "INSERT INTO bars VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (ticker, day.isoformat(), base, base + 3, base - 3, close,
                     1000, SNAPSHOT_AS_OF.isoformat()),
                )
                connection.execute(
                    "INSERT INTO coverage VALUES (?, ?, ?)",
                    (ticker, day.isoformat(), SNAPSHOT_AS_OF.isoformat()),
                )


def _snapshot_ids(cache_path):
    schedule = sessions(ORIGIN, DAY_B)
    eligible = tuple(completed_sessions(schedule, SNAPSHOT_AS_OF).index)
    ids = {}
    with sqlite3.connect(cache_path) as connection:
        for ticker in TICKERS:
            snapshot = _snapshot(
                connection, ticker, (ticker, "SPY"), eligible,
                ORIGIN, DAY_B, SNAPSHOT_AS_OF, None,
            )
            ids[ticker] = snapshot.snapshot_id
    return ids


def _prediction_rows(snapshot_ids):
    rows = []
    for source in ("historical_reconstruction", "live_forecast"):
        for ticker in TICKERS:
            for target, origin in ((DAY_A, ORIGIN), (DAY_B, DAY_A)):
                schedule = sessions(origin, origin)
                available_at = schedule.loc[origin, "available_at"].to_pydatetime()
                issued_at = available_at + timedelta(minutes=1)
                for model in MODELS:
                    rows.append({
                        "ticker": ticker,
                        "origin_date": origin.isoformat(),
                        "target_date": target.isoformat(),
                        "model": model,
                        "predicted_up": True,
                        "probability_up": 0.60,
                        "threshold": 0.55,
                        "actual_up": True,
                        "source_type": source,
                        "issued_at": issued_at.isoformat() if source == "live_forecast" else "",
                        "fit_cutoff": origin.isoformat(),
                        "selection_cutoff": origin.isoformat(),
                        "snapshot_id": snapshot_ids[ticker],
                        "model_version": f"{model}-version-1",
                        "policy": "synthetic-fixture-only",
                    })
    return pd.DataFrame(rows)


def _config(cache_path, snapshot_ids):
    return {
        "evaluation_kind": "synthetic_test",
        "data_snapshot_reference": "synthetic-snapshot-reference-1",
        "final_run_reference_at": SNAPSHOT_AS_OF.isoformat(),
        "run_id": "synthetic-test-run-1",
        "run_label": "SYNTHETIC TEST FIXTURE - NOT OFFICIAL RESULTS",
        "configuration_version": "synthetic-test-config-1",
        "starting_capital": 2000,
        "allocations": {ticker: 1000 for ticker in TICKERS},
        "transaction_cost_rate": 0.001,
        "slippage_rate": 0.0,
        "confidence_band": 0.05,
        "primary_model": PRIMARY,
        "comparison_model": COMPARISON,
        "model_versions": {model: f"{model}-version-1" for model in MODELS},
        "model_thresholds": {
            ticker: {model: 0.55 for model in MODELS} for ticker in TICKERS
        },
        "start_date": DAY_A.isoformat(),
        "end_date": DAY_B.isoformat(),
        "snapshot_start": ORIGIN.isoformat(),
        "snapshot_end": DAY_B.isoformat(),
        "snapshot_as_of": SNAPSHOT_AS_OF.isoformat(),
        "data_cutoff_at": SNAPSHOT_AS_OF.isoformat(),
        "approved_cache_sha256": hashlib.sha256(cache_path.read_bytes()).hexdigest(),
        "expected_snapshot_ids": snapshot_ids,
        "expected_periods_by_source": {
            "historical_reconstruction": {
                "start_date": DAY_A.isoformat(), "end_date": DAY_B.isoformat(),
                "session_count": 2,
            },
            "live_forecast": {
                "start_date": DAY_A.isoformat(), "end_date": DAY_B.isoformat(),
                "session_count": 2,
            },
        },
    }


def _write_inputs(tmp_path, *, missing=()):
    cache_path = tmp_path / "synthetic-market.sqlite"
    _create_cache(cache_path, missing=missing)
    snapshot_ids = _snapshot_ids(cache_path)
    prediction_path = tmp_path / "synthetic-predictions.csv"
    _prediction_rows(snapshot_ids).to_csv(prediction_path, index=False)
    config_path = tmp_path / "synthetic-config.json"
    config_path.write_text(json.dumps(_config(cache_path, snapshot_ids)), encoding="utf-8")
    return cache_path, prediction_path, config_path


def _refresh_input_snapshot_references(cache_path, prediction_path, config_path):
    snapshot_ids = _snapshot_ids(cache_path)
    predictions = pd.read_csv(prediction_path)
    predictions["snapshot_id"] = predictions.ticker.map(snapshot_ids)
    predictions.to_csv(prediction_path, index=False)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["approved_cache_sha256"] = hashlib.sha256(cache_path.read_bytes()).hexdigest()
    config["expected_snapshot_ids"] = snapshot_ids
    config_path.write_text(json.dumps(config), encoding="utf-8")


def test_validation_only_checks_inputs_without_running_profitability(tmp_path, monkeypatch):
    cache, predictions, config = _write_inputs(tmp_path)

    def unexpected_calculation(*args, **kwargs):
        raise AssertionError("validation-only must not run profitability calculations")

    monkeypatch.setattr(runner, "run_profitability", unexpected_calculation)

    report = runner.validate_files(cache, predictions, config)

    assert report.ready
    assert set(report.model_ids) == set(MODELS)
    assert report.source_types == ("historical_reconstruction", "live_forecast")
    assert report.prediction_count == 16
    assert report.ticker_counts == {"AAA": 8, "BBB": 8}
    assert report.timing_ineligible_count == 0
    assert report.coverage_by_model_source[(PRIMARY, "historical_reconstruction")]["expected"] == 4


def test_validation_accepts_exact_ticker_specific_model_versions(tmp_path):
    cache, predictions, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    version_map = {
        "AAA": {PRIMARY: "aaa-primary-v2", COMPARISON: "aaa-comparison-v1"},
        "BBB": {PRIMARY: "bbb-primary-v4", COMPARISON: "bbb-comparison-v3"},
    }
    config.pop("model_versions")
    config["model_versions_by_ticker"] = version_map
    config_path.write_text(json.dumps(config), encoding="utf-8")
    rows = pd.read_csv(predictions)
    rows["model_version"] = [version_map[row.ticker][row.model] for row in rows.itertuples()]
    rows.to_csv(predictions, index=False)

    report = runner.validate_files(cache, predictions, config_path)

    assert report.ready
    assert report.model_versions == {
        PRIMARY: ("aaa-primary-v2", "bbb-primary-v4"),
        COMPARISON: ("aaa-comparison-v1", "bbb-comparison-v3"),
    }


def test_incomplete_ticker_specific_versions_do_not_fall_back_to_global_map(tmp_path):
    cache, predictions, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["model_versions_by_ticker"] = {
        "AAA": {PRIMARY: "aaa-primary-v2", COMPARISON: "aaa-comparison-v1"},
        "BBB": {PRIMARY: "bbb-primary-v4"},
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = runner.validate_files(cache, predictions, config_path)

    assert not report.ready
    assert any("model version mismatch or unavailable" in error for error in report.errors)


def test_runner_writes_separate_scorecards_and_auditable_outputs(tmp_path):
    cache, predictions, config = _write_inputs(tmp_path)
    output_dir = tmp_path / "synthetic-output"

    result = runner.run_files(cache, predictions, config, output_dir)

    assert result.complete
    assert set(result.summary.model) == set(MODELS)
    assert set(result.summary.source_type) == {
        "historical_reconstruction", "live_forecast",
    }
    expected_files = {
        "summary_scorecard.csv", "prediction_ledger.csv", "trade_ledger.csv",
        "daily_portfolio.csv", "benchmark_daily.csv", "benchmark_performance.csv",
        "exclusions.csv", "low_confidence.csv", "reproducibility_manifest.json",
    }
    assert expected_files <= {path.name for path in output_dir.iterdir()}
    summary = pd.read_csv(output_dir / "summary_scorecard.csv")
    assert len(summary) == 4
    assert set(summary.source_type) == {"historical_reconstruction", "live_forecast"}
    assert summary.coverage_rate.eq(100.0).all()
    assert summary.expected_prediction_count.eq(4).all()
    assert summary.supplied_prediction_count.eq(4).all()
    assert summary.eligible_prediction_count.eq(4).all()
    assert summary.scored_prediction_count.eq(4).all()
    assert summary.strategy_gross_return.to_numpy() == pytest.approx([0.01] * 4)
    assert summary.strategy_net_return.to_numpy() == pytest.approx(
        [1.01 * (0.999 / 1.001) ** 2 - 1] * 4,
    )
    assert (summary.strategy_gross_return > summary.strategy_net_return).all()
    assert summary.slippage_rate_per_side.eq(0.0).all()
    assert summary.missing_prediction_count.eq(0).all()
    manifest = json.loads((output_dir / "reproducibility_manifest.json").read_text())
    assert manifest["evaluation_kind"] == "synthetic_test"
    assert manifest["source_revision"]
    assert manifest["source_revision_is_final_test_commit"] is False
    assert manifest["data_snapshot_reference"] == "synthetic-snapshot-reference-1"
    assert manifest["models"]["thresholds_by_ticker"]["AAA"][PRIMARY] == 0.55
    assert manifest["output_sha256"]["summary_scorecard.csv"]


def test_runner_manifest_preserves_per_ticker_model_versions(tmp_path):
    cache, predictions, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    versions = {
        "AAA": {PRIMARY: "aaa-primary-v2", COMPARISON: "aaa-comparison-v2"},
        "BBB": {PRIMARY: "bbb-primary-v3", COMPARISON: "bbb-comparison-v4"},
    }
    config["model_versions_by_ticker"] = versions
    config_path.write_text(json.dumps(config), encoding="utf-8")
    rows = pd.read_csv(predictions)
    rows["model_version"] = [versions[row.ticker][row.model] for row in rows.itertuples()]
    rows.to_csv(predictions, index=False)

    runner.run_files(cache, predictions, config_path, tmp_path / "synthetic-version-output")

    manifest = json.loads((tmp_path / "synthetic-version-output" / "reproducibility_manifest.json").read_text())
    assert manifest["models"]["versions_by_ticker"] == versions


@pytest.mark.parametrize("cache_failure", ["missing", "malformed", "incompatible", "unreadable"])
def test_validation_only_reports_cache_failures_without_tracebacks_or_writes(
    tmp_path, capsys, monkeypatch, cache_failure,
):
    cache, predictions, config = _write_inputs(tmp_path)
    supplied_cache = cache
    if cache_failure == "missing":
        supplied_cache = tmp_path / "does-not-exist.sqlite"
    elif cache_failure == "malformed":
        cache.write_text("not a sqlite database", encoding="utf-8")
    elif cache_failure == "incompatible":
        with sqlite3.connect(cache) as connection:
            connection.executescript("DROP TABLE bars; DROP TABLE coverage; DROP TABLE splits;")
            connection.execute("CREATE TABLE unrelated (value TEXT)")
    elif cache_failure == "unreadable":
        def unreadable(_path):
            raise PermissionError("access denied")
        monkeypatch.setattr(runner, "_read_only_connection", unreadable)

    report = runner.validate_files(supplied_cache, predictions, config)
    exit_code = runner.main([
        "--cache", str(supplied_cache), "--predictions", str(predictions),
        "--config", str(config), "--output-dir", str(tmp_path / "synthetic-cache-failure"),
        "--validate-only",
    ])
    payload = json.loads(capsys.readouterr().out)

    assert not report.ready
    assert any("cache" in error.lower() or "market" in error.lower() for error in report.errors)
    assert exit_code == 2
    assert payload["ready"] is False
    assert payload["errors"]
    if cache_failure == "missing":
        assert not supplied_cache.exists()


def test_failed_cache_validation_cannot_create_profitability_outputs(tmp_path):
    cache, predictions, config = _write_inputs(tmp_path)
    missing_cache = tmp_path / "never-create-this.sqlite"
    output = tmp_path / "synthetic-failed-evaluation"

    with pytest.raises(runner.EvaluationInputError):
        runner.run_files(missing_cache, predictions, config, output)

    assert not missing_cache.exists()
    assert not output.exists()


def test_existing_output_directory_is_never_overwritten(tmp_path):
    cache, predictions, config = _write_inputs(tmp_path)
    output_dir = tmp_path / "existing-output"
    output_dir.mkdir()
    sentinel = output_dir / "keep.txt"
    sentinel.write_text("existing")

    with pytest.raises(runner.EvaluationInputError, match="already exists"):
        runner.run_files(cache, predictions, config, output_dir)

    assert sentinel.read_text() == "existing"


def test_synthetic_outputs_require_a_separate_synthetic_directory(tmp_path):
    cache, predictions, config = _write_inputs(tmp_path)

    with pytest.raises(runner.EvaluationInputError, match="separate directory"):
        runner.run_files(cache, predictions, config, tmp_path / "outputs")


def test_official_execution_requires_two_explicit_authorization_gates(tmp_path):
    cache, predictions, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    final_reference = datetime(2026, 11, 5, 2, tzinfo=timezone.utc)
    historical_window = runner._last21_completed_sessions(final_reference)
    config["evaluation_kind"] = "official"
    config["official_evaluation_authorized"] = True
    config["starting_capital"] = 10_000
    config["allocations"] = {ticker: 2_000 for ticker in ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")}
    config["final_run_reference_at"] = final_reference.isoformat()
    config["expected_periods_by_source"]["historical_reconstruction"] = {
        "start_date": historical_window[0].isoformat(),
        "end_date": historical_window[-1].isoformat(),
        "session_count": 21,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(runner.EvaluationInputError, match="separate approval"):
        runner.run_files(cache, predictions, config_path, tmp_path / "official-output")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("wrong_cache_hash", "cache SHA-256"),
        ("wrong_snapshot_id", "snapshot ID"),
        ("wrong_primary_model", "primary model"),
        ("missing_ticker", "ticker coverage"),
        ("unknown_source", "source_type"),
    ],
)
def test_input_validation_reports_unready_records(tmp_path, change, message):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    rows = pd.read_csv(predictions_path)
    if change == "wrong_cache_hash":
        config["approved_cache_sha256"] = "0" * 64
    elif change == "wrong_snapshot_id":
        rows.loc[0, "snapshot_id"] = "wrong-snapshot"
    elif change == "wrong_primary_model":
        config["primary_model"] = "model-family-alias"
    elif change == "missing_ticker":
        rows = rows.loc[rows.ticker.ne("BBB")]
    elif change == "unknown_source":
        rows.loc[0, "source_type"] = "unspecified"
    rows.to_csv(predictions_path, index=False)
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = runner.validate_files(cache, predictions_path, config_path)

    assert not report.ready
    assert any(message in error for error in report.errors)


def test_ineligible_live_calls_are_excluded_but_remain_in_coverage_denominator(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    opening = sessions(DAY_A, DAY_A).loc[DAY_A, "opens_at"].to_pydatetime()
    rows.loc[
        rows.source_type.eq("live_forecast") & rows.model.eq(PRIMARY) & rows.ticker.eq("AAA")
        & rows.target_date.eq(DAY_A.isoformat()), "issued_at",
    ] = opening.isoformat()
    rows.to_csv(predictions_path, index=False)

    report = runner.validate_files(cache, predictions_path, config_path)
    result = runner.run_files(cache, predictions_path, config_path, tmp_path / "synthetic-timing-exclusion-output")
    counts = report.coverage_by_model_source[(PRIMARY, "live_forecast")]

    assert report.ready
    assert report.timing_ineligible_count == 1
    assert counts["expected"] == 4 and counts["supplied"] == 4
    assert counts["eligible"] == 3 and counts["scored"] == 3
    assert counts["excluded"] == 1 and counts["coverage_rate"] == 75.0
    row = result.summary.loc[
        result.summary.model.eq(PRIMARY) & result.summary.source_type.eq("live_forecast")
    ].iloc[0]
    assert row.excluded_prediction_count == 1
    assert row.scored_prediction_count == 3


def test_invalid_price_coverage_is_reported_and_run_results_stay_incomplete(tmp_path):
    cache, predictions, config = _write_inputs(tmp_path)
    with sqlite3.connect(cache) as connection:
        connection.execute(
            "UPDATE bars SET open=0 WHERE symbol='AAA' AND session=?", (DAY_B.isoformat(),),
        )
    _refresh_input_snapshot_references(cache, predictions, config)
    report = runner.validate_files(cache, predictions, config)

    assert report.ready
    assert any("invalid required evaluation price" in warning for warning in report.warnings)

    result = runner.run_files(cache, predictions, config, tmp_path / "synthetic-incomplete")

    assert not result.complete
    assert result.summary.benchmark_net_return.isna().any()
    assert not result.summary.complete.all()


def test_market_outcomes_are_reconciled_using_split_adjusted_features(tmp_path):
    cache, predictions, config = _write_inputs(tmp_path)
    with sqlite3.connect(cache) as connection:
        connection.execute(
            "UPDATE bars SET open=50, high=55, low=45, close=50 WHERE symbol='BBB' AND session=?",
            (DAY_A.isoformat(),),
        )
        connection.execute(
            "UPDATE bars SET open=50, high=55, low=45, close=51 WHERE symbol='BBB' AND session=?",
            (DAY_B.isoformat(),),
        )
        connection.execute(
            "INSERT INTO splits VALUES (?, ?, ?, ?, ?)",
            ("synthetic-bbb-split", "BBB", DAY_A.isoformat(), DAY_A.isoformat(), 2.0),
        )
    _refresh_input_snapshot_references(cache, predictions, config)

    report = runner.validate_files(cache, predictions, config)

    assert report.ready
    assert report.outcome_checked_count == 16
    assert report.outcome_mismatch_count == 0
    assert report.actual_outcome_status == "matched"


def test_actual_up_mismatch_blocks_readiness_and_profitability_outputs(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    rows.loc[0, "actual_up"] = False
    rows.to_csv(predictions_path, index=False)

    report = runner.validate_files(cache, predictions_path, config_path)
    output = tmp_path / "synthetic-outcome-mismatch"
    with pytest.raises(runner.EvaluationInputError, match="actual_up mismatch"):
        runner.run_files(cache, predictions_path, config_path, output)

    assert not report.ready
    assert report.outcome_mismatch_count == 1
    assert any("actual_up mismatch" in error for error in report.errors)
    assert not output.exists()


def test_historical_accuracy_reference_is_compared_by_prediction_key(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    historical = rows.loc[rows.source_type.eq("historical_reconstruction")].copy()
    historical["correct"] = historical.predicted_up.eq(historical.actual_up)
    reference = tmp_path / "synthetic-historical-accuracy.csv"
    historical.to_csv(reference, index=False)

    report = runner.validate_files(cache, predictions_path, config_path, reference)

    assert report.actual_accuracy_reference_status == "matched"
    assert report.accuracy_reference_matched_count == 8
    assert report.accuracy_reference_mismatch_count == 0


def test_historical_accuracy_reference_mismatch_blocks_readiness(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    historical = rows.loc[rows.source_type.eq("historical_reconstruction")].copy()
    historical["correct"] = historical.predicted_up.eq(historical.actual_up)
    historical.loc[historical.index[0], "correct"] = False
    reference = tmp_path / "synthetic-historical-accuracy.csv"
    historical.to_csv(reference, index=False)

    report = runner.validate_files(cache, predictions_path, config_path, reference)

    assert not report.ready
    assert report.actual_accuracy_reference_status == "mismatch"
    assert report.accuracy_reference_mismatch_count == 1
    assert any("historical accuracy reference mismatch" in error for error in report.errors)


def test_historical_accuracy_reconciliation_preserves_unscored_missing_outcomes(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    historical = rows.loc[rows.source_type.eq("historical_reconstruction")].copy()
    historical["correct"] = historical.predicted_up.eq(historical.actual_up)
    missing_index = historical.index[0]
    rows["actual_up"] = rows.actual_up.astype(object)
    historical["actual_up"] = historical.actual_up.astype(object)
    historical["correct"] = historical.correct.astype(object)
    rows.loc[missing_index, "actual_up"] = pd.NA
    historical.loc[missing_index, ["actual_up", "correct"]] = pd.NA
    rows.to_csv(predictions_path, index=False)
    reference = tmp_path / "synthetic-historical-accuracy.csv"
    historical.to_csv(reference, index=False)

    report = runner.validate_files(cache, predictions_path, config_path, reference)

    assert report.ready
    assert report.actual_accuracy_reference_status == "matched"
    assert report.accuracy_reference_matched_count == 8


def test_partial_prediction_coverage_keeps_expected_denominator(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    rows = rows.loc[~(
        rows.ticker.eq("AAA") & rows.target_date.eq(DAY_A.isoformat())
        & rows.model.eq(PRIMARY) & rows.source_type.eq("live_forecast")
    )]
    rows.to_csv(predictions_path, index=False)

    result = runner.run_files(cache, predictions_path, config_path, tmp_path / "synthetic-partial-output")

    record = result.summary.loc[
        result.summary.model.eq(PRIMARY) & result.summary.source_type.eq("live_forecast")
    ].iloc[0]
    assert record.expected_prediction_count == 4
    assert record.supplied_prediction_count == 3
    assert record.eligible_prediction_count == 3
    assert record.scored_prediction_count == 3
    assert record.missing_prediction_count == 1
    assert record.excluded_prediction_count == 0
    assert record.coverage_rate == 75.0
    assert record.directional_accuracy == 1.0


def test_zero_scored_coverage_is_zero_but_accuracy_is_unavailable(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    rows["actual_up"] = float("nan")
    rows.to_csv(predictions_path, index=False)

    result = runner.run_files(cache, predictions_path, config_path, tmp_path / "synthetic-zero-score-output")

    assert result.summary.coverage_rate.eq(0.0).all()
    assert result.summary.expected_prediction_count.eq(4).all()
    assert result.summary.supplied_prediction_count.eq(4).all()
    assert result.summary.eligible_prediction_count.eq(4).all()
    assert result.summary.scored_prediction_count.eq(0).all()
    assert result.summary.unscored_prediction_count.eq(4).all()
    assert result.summary.directional_accuracy.isna().all()


def test_zero_supplied_coverage_is_reported_without_inventing_predictions(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    columns = pd.read_csv(predictions_path).columns
    pd.DataFrame(columns=columns).to_csv(predictions_path, index=False)
    report = runner.validate_files(cache, predictions_path, config_path)
    assert not report.ready
    assert any("no prediction records" in error for error in report.errors)
    assert len(report.coverage_by_model_source) == 4
    assert all(row["expected"] == 4 and row["supplied"] == 0 and row["coverage_rate"] == 0
               for row in report.coverage_by_model_source.values())


def test_complete_five_stock_historical_window_has_105_expected_predictions():
    reference = datetime(2026, 11, 5, 2, tzinfo=timezone.utc)
    window = runner._last21_completed_sessions(reference)
    config = {
        "allocations": {ticker: 2_000 for ticker in ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")},
        "primary_model": PRIMARY,
        "comparison_model": COMPARISON,
        "expected_periods_by_source": {
            "historical_reconstruction": {
                "start_date": window[0].isoformat(), "end_date": window[-1].isoformat(),
                "session_count": len(window),
            },
        },
    }
    empty = pd.DataFrame(columns=["ticker", "target_date", "model", "source_type", "_timing_ok", "_scoring_ok"])

    counts = runner._coverage_counts(empty, config)

    assert len(window) == 21
    assert counts[(PRIMARY, "historical_reconstruction")]["expected"] == 105
    assert counts[(PRIMARY, "historical_reconstruction")]["coverage_rate"] == 0


def test_official_historical_window_is_derived_from_final_run_reference():
    reference = datetime(2026, 11, 5, 2, tzinfo=timezone.utc)
    window = runner._last21_completed_sessions(reference)
    schedule = sessions(window[0], window[-1])

    assert len(window) == 21
    assert window[-1] == date(2026, 11, 4)
    assert all(value <= reference for value in schedule.available_at)
    assert all(value <= reference for value in schedule.closes_at)


def test_final_run_reference_uses_the_inclusive_815_pm_new_york_publication_cutoff():
    just_before_cutoff = datetime(2026, 11, 5, 1, 14, tzinfo=timezone.utc)
    at_cutoff = datetime(2026, 11, 5, 1, 15, tzinfo=timezone.utc)

    before_window = runner._last21_completed_sessions(just_before_cutoff)
    cutoff_window = runner._last21_completed_sessions(at_cutoff)

    assert before_window[-1] == date(2026, 11, 3)
    assert cutoff_window[-1] == date(2026, 11, 4)


def test_ticker_specific_thresholds_are_used_for_inclusive_confidence_boundary(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    rows = pd.read_csv(predictions_path)
    config["model_thresholds"]["AAA"] = {model: 0.60 for model in MODELS}
    rows.loc[rows.ticker.eq("AAA"), "threshold"] = 0.60
    rows.loc[rows.ticker.eq("AAA"), "probability_up"] = 0.65
    rows.to_csv(predictions_path, index=False)
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = runner.validate_files(cache, predictions_path, config_path)
    result = runner.run_files(cache, predictions_path, config_path, tmp_path / "synthetic-confidence-output")

    assert report.ready
    records = result.prediction_records.loc[result.prediction_records.ticker.eq("AAA")]
    assert records.threshold.eq(0.60).all()
    assert records.low_confidence.eq(True).all()
    other = result.prediction_records.loc[result.prediction_records.ticker.eq("BBB")]
    assert other.threshold.eq(0.55).all()


def test_official_config_rejects_historical_period_not_last_21_sessions(tmp_path):
    cache, _, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    reference = datetime(2026, 11, 5, 2, tzinfo=timezone.utc)
    window = runner._last21_completed_sessions(reference)
    config.update({
        "evaluation_kind": "official",
        "starting_capital": 10_000,
        "allocations": {ticker: 2_000 for ticker in ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")},
        "final_run_reference_at": reference.isoformat(),
    })
    config["expected_periods_by_source"]["historical_reconstruction"] = {
        "start_date": window[1].isoformat(), "end_date": window[-1].isoformat(),
        "session_count": 20,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(runner.EvaluationInputError, match="last 21 completed"):
        runner._load_config(config_path)


def test_duplicate_predictions_are_rejected_and_do_not_inflate_coverage(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    rows = pd.concat([rows, rows.iloc[[0]]], ignore_index=True)
    rows.to_csv(predictions_path, index=False)

    report = runner.validate_files(cache, predictions_path, config_path)

    assert not report.ready
    assert any("duplicate" in error for error in report.errors)
    duplicate_key = (PRIMARY, "historical_reconstruction")
    assert report.coverage_by_model_source[duplicate_key]["supplied"] == 4
    assert report.coverage_by_model_source[duplicate_key]["coverage_rate"] == 100.0


def test_each_prediction_source_uses_its_configured_evaluation_period(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["expected_periods_by_source"]["live_forecast"] = {
        "start_date": DAY_B.isoformat(), "end_date": DAY_B.isoformat(), "session_count": 1,
    }
    rows = pd.read_csv(predictions_path)
    rows = rows.loc[~(
        rows.source_type.eq("live_forecast") & rows.target_date.eq(DAY_A.isoformat())
    )]
    rows.to_csv(predictions_path, index=False)
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = runner.validate_files(cache, predictions_path, config_path)

    assert report.ready
    assert report.coverage_by_model_source[(PRIMARY, "live_forecast")]["expected"] == 2
    assert report.coverage_by_model_source[(PRIMARY, "live_forecast")]["supplied"] == 2
    assert report.coverage_by_model_source[(PRIMARY, "historical_reconstruction")]["expected"] == 4


def test_absent_model_source_group_is_reported_with_zero_coverage(tmp_path):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    rows = pd.read_csv(predictions_path)
    rows = rows.loc[~(
        rows.model.eq(COMPARISON) & rows.source_type.eq("live_forecast")
    )]
    rows.to_csv(predictions_path, index=False)

    report = runner.validate_files(cache, predictions_path, config_path)
    result = runner.run_files(cache, predictions_path, config_path, tmp_path / "synthetic-missing-group-output")

    assert report.ready
    count = report.coverage_by_model_source[(COMPARISON, "live_forecast")]
    assert count["expected"] == 4 and count["supplied"] == 0 and count["coverage_rate"] == 0
    row = result.summary.loc[
        result.summary.model.eq(COMPARISON) & result.summary.source_type.eq("live_forecast")
    ].iloc[0]
    assert row.scored_prediction_count == 0
    assert row.missing_prediction_count == 4
    assert pd.isna(row.directional_accuracy)
    missing_exclusions = result.exclusions.loc[
        result.exclusions.model.eq(COMPARISON)
        & result.exclusions.source_type.eq("live_forecast")
        & result.exclusions.reason.eq("prediction_missing")
    ]
    assert len(missing_exclusions) == 4
    assert not result.complete


@pytest.mark.parametrize("case", ["valid", "mismatch", "missing"])
def test_ticker_specific_model_versions(tmp_path, case):
    cache, predictions_path, config_path = _write_inputs(tmp_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    rows = pd.read_csv(predictions_path)

    versions = {
        model: {
            ticker: f"{model}-{ticker}-version-1"
            for ticker in TICKERS
        }
        for model in MODELS
    }

    rows["model_version"] = [
        versions[model][ticker]
        for model, ticker in zip(rows["model"], rows["ticker"])
    ]

    ticker = next(iter(TICKERS))

    if case == "mismatch":
        versions[PRIMARY][ticker] = "incorrect-version"
    elif case == "missing":
        del versions[PRIMARY][ticker]

    config["model_versions"] = versions
    rows.to_csv(predictions_path, index=False)
    config_path.write_text(json.dumps(config), encoding="utf-8")

    report = runner.validate_files(
        cache, predictions_path, config_path
    )

    if case == "valid":
        assert report.ready, report.errors
    else:
        assert not report.ready
        assert any(
            "model version mismatch" in error
            for error in report.errors
        )


def _provisional_inputs(tmp_path):
    """A complete artificial 21-session five-stock grid for mode testing only."""
    tickers = ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA")
    window = runner._last21_completed_sessions(SNAPSHOT_AS_OF)
    origin = sessions(window[0] - timedelta(days=10), window[0]).index[-2]
    days = (origin, *window)
    cache = tmp_path / "market.sqlite"
    _create_cache(cache)
    with sqlite3.connect(cache) as connection:
        connection.execute("DELETE FROM bars")
        connection.execute("DELETE FROM coverage")
        for ticker in (*tickers, "SPY"):
            for idx, day in enumerate(days):
                close = 100.0 + idx
                connection.execute(
                    "INSERT INTO bars VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (ticker, day.isoformat(), close - 0.5, close + 1, close - 1,
                     close, 1000, SNAPSHOT_AS_OF.isoformat()),
                )
                connection.execute(
                    "INSERT INTO coverage VALUES (?, ?, ?)",
                    (ticker, day.isoformat(), SNAPSHOT_AS_OF.isoformat()),
                )
        ids = {ticker: _snapshot(connection, ticker, (ticker, "SPY"), days,
                                 origin, window[-1], SNAPSHOT_AS_OF, None).snapshot_id
               for ticker in tickers}
    config = _config(cache, ids)
    config.update(
        evaluation_kind=runner.PROVISIONAL_KIND,
        run_label=runner.PROVISIONAL_LABEL + " - synthetic test fixture",
        run_id="provisional-test",
        configuration_version="provisional-test-v1",
        official_evaluation_authorized=False,
        provenance_limitations=["Artificial fixture tests the mode; not a real-data result."],
        starting_capital=10000,
        allocations={ticker: 2000 for ticker in tickers},
        model_thresholds={ticker: {model: 0.55 for model in MODELS} for ticker in tickers},
        snapshot_start=origin.isoformat(),
        snapshot_end=window[-1].isoformat(),
        expected_periods_by_source={"historical_reconstruction": {
            "start_date": window[0].isoformat(), "end_date": window[-1].isoformat(),
            "session_count": 21,
        }},
    )
    # Calculate the hash only after SQLite's write transaction has closed.
    config["approved_cache_sha256"] = hashlib.sha256(cache.read_bytes()).hexdigest()
    rows = pd.DataFrame([
        {"ticker": ticker, "origin_date": previous.isoformat(), "target_date": target.isoformat(),
         "model": model, "predicted_up": True, "probability_up": 0.60,
         "threshold": 0.55, "actual_up": True, "correct": True,
         "source_type": "historical_reconstruction", "issued_at": "",
         "fit_cutoff": date(2025, 10, 31).isoformat(),
         "selection_cutoff": date(2025, 10, 31).isoformat(),
         "snapshot_id": ids[ticker], "model_version": f"{model}-version-1",
         "policy": "synthetic-fixture-only"}
        for ticker in tickers for previous, target in zip(days, days[1:]) for model in MODELS
    ])
    prediction = tmp_path / "predictions.csv"
    reference = tmp_path / "reference.csv"
    config_path = tmp_path / "config.json"
    rows.to_csv(prediction, index=False)
    rows.to_csv(reference, index=False)
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return cache, prediction, config_path, reference


def test_provisional_separate_mode_requires_confirmation_and_labels_outputs(tmp_path, monkeypatch):
    cache, prediction, config, reference = _provisional_inputs(tmp_path)
    output = tmp_path / "provisional-result"
    monkeypatch.setattr(runner, "_git_revision", lambda: ("a" * 40, False))
    with pytest.raises(runner.EvaluationInputError, match="own confirmation"):
        runner.run_files(cache, prediction, config, output,
                         historical_accuracy_reference_path=reference)
    assert not output.exists()
    with pytest.raises(runner.EvaluationInputError, match="never official confirmation"):
        runner.run_files(cache, prediction, config, output, provisional_authorized=True,
                         official_authorized=True, historical_accuracy_reference_path=reference)
    with pytest.raises(runner.EvaluationInputError, match="separate provisional-"):
        runner.run_files(cache, prediction, config, tmp_path / "official-result",
                         provisional_authorized=True, historical_accuracy_reference_path=reference)
    report = runner.validate_files(cache, prediction, config, reference)
    assert report.ready, report.errors
    result = runner.run_files(cache, prediction, config, output,
                              provisional_authorized=True, historical_accuracy_reference_path=reference)
    assert result.complete
    assert len(result.summary) == 2
    manifest = json.loads((output / "reproducibility_manifest.json").read_text())
    assert manifest["evaluation_kind"] == runner.PROVISIONAL_KIND
    assert manifest["official_evaluation_authorized"] is False
    assert manifest["historical_accuracy_reference_matched_count"] == 210
    assert manifest["provenance_limitations"]
    for name, digest in manifest["output_sha256"].items():
        path = output / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        table = pd.read_csv(path)
        assert "official_evaluation_authorized" in table
        assert table.evaluation_kind.eq(runner.PROVISIONAL_KIND).all()
        assert table.official_evaluation_authorized.eq(False).all()


def test_provisional_rejects_missing_reference_and_incomplete_real_coverage(tmp_path):
    cache, prediction, config, reference = _provisional_inputs(tmp_path)
    report = runner.validate_files(cache, prediction, config)
    assert not report.ready
    assert any("210 historical accuracy reference matches" in item for item in report.errors)
    rows = pd.read_csv(prediction)
    rows["actual_up"] = rows.actual_up.astype("boolean")
    rows.loc[0, "actual_up"] = pd.NA
    rows["scoring_eligible"] = True
    rows.to_csv(prediction, index=False)
    report = runner.validate_files(cache, prediction, config, reference)
    assert not report.ready
    assert any("210 eligible, scored predictions" in item for item in report.errors)


@pytest.mark.parametrize("change, message", [
    ({"official_evaluation_authorized": True}, "deny official"),
    ({"run_label": "Official"}, "run_label"),
    ({"provenance_limitations": []}, "provenance limitations"),
    ({"model_artifacts_by_ticker": {"AAPL": {"model": {"enable_aapl_legacy_metadata_exception": True}}}}, "legacy artifact exceptions"),
])
def test_provisional_config_rejects_unsafe_metadata(tmp_path, change, message):
    _, _, config_path, _ = _provisional_inputs(tmp_path)
    config = json.loads(config_path.read_text())
    config.update(change)
    config_path.write_text(json.dumps(config))
    with pytest.raises(runner.EvaluationInputError, match=message):
        runner._load_config(config_path)
