from datetime import date, datetime, timedelta, timezone
from math import isclose

import pandas as pd
import pytest

from quantsight.data import MarketSnapshot
from quantsight.profitability import ProfitabilityConfig, run_profitability
from quantsight.provider import Bar, MarketRows, Split
from quantsight.sessions import sessions


ORIGIN = date(2026, 11, 2)
DAY_A = date(2026, 11, 3)
DAY_B = date(2026, 11, 4)
DAY_C = date(2026, 11, 5)
DAY_D = date(2026, 11, 6)
DAY_E = date(2026, 11, 9)
DAY_F = date(2026, 11, 10)
PRIMARY = "logistic"
COMPARISON = "phase3_forest"
MODELS = (PRIMARY, COMPARISON)
STAMP = datetime(2026, 11, 10, 12, tzinfo=timezone.utc)


def _bar(ticker, session, opening, close, *, volume=100):
    finite_close = close if pd.notna(close) else opening
    high = max(opening, finite_close) + 1
    low = min(opening, finite_close) - 1
    return Bar(ticker, session, opening, high, low, close, volume)


def _snapshot(ticker, bars, splits=()):
    dates = [bar.session for bar in bars]
    return MarketSnapshot(
        ticker=ticker, start=min(dates), end=max(dates), as_of=STAMP,
        rows=MarketRows(tuple(bars), tuple(splits)), snapshot_id=f"synthetic-{ticker}",
        fetched_at=STAMP, latest_available_dates={}, missing_sessions={},
    )


def _origin_for(target):
    schedule = sessions(ORIGIN, target)
    return schedule.index[-2]


def _predictions(
    target_dates,
    *,
    tickers="XYZ",
    signals=None,
    actuals=None,
    models=MODELS,
    probabilities=None,
    thresholds=None,
    source="historical_reconstruction",
    issued_at=None,
):
    """Build synthetic rows matching replay or optimization prediction output."""
    signals = signals or [True] * len(target_dates)
    actuals = actuals or [True] * len(target_dates)
    if isinstance(tickers, str):
        tickers = [tickers] * len(target_dates)
    rows = []
    for target_index, (ticker, target, signal, actual) in enumerate(
        zip(tickers, target_dates, signals, actuals, strict=True)
    ):
        origin = _origin_for(target)
        for model in models:
            probability = (probabilities or {}).get(model)
            if isinstance(probability, list):
                probability = probability[target_index]
            if probability is None:
                probability = 0.60 if signal else 0.40
            threshold = (thresholds or {}).get(model, 0.55 if model == PRIMARY else 0.50)
            if isinstance(threshold, list):
                threshold = threshold[target_index]
            rows.append({
                "ticker": ticker, "origin_date": origin, "target_date": target, "model": model,
                "predicted_up": signal, "probability_up": probability, "threshold": threshold,
                "actual_up": actual, "source_type": source, "issued_at": issued_at,
                "fit_cutoff": origin, "selection_cutoff": origin,
                "snapshot_id": f"synthetic-{ticker}",
            })
    return pd.DataFrame(rows)


def _config(ticker="XYZ", capital=1_001.0, *, start=DAY_A, end=DAY_A, **kwargs):
    return ProfitabilityConfig(
        starting_capital=capital, allocations={ticker: capital},
        primary_model=PRIMARY, comparison_model=COMPARISON,
        start_date=start, end_date=end, **kwargs,
    )


def _run(predictions, bars, *, splits=(), config=None):
    ticker = str(predictions.ticker.iloc[0])
    return run_profitability(
        predictions, [_snapshot(ticker, bars, splits)],
        config or _config(ticker, start=min(predictions.target_date), end=max(predictions.target_date)),
    )


def _primary(result):
    return result.summary.set_index("role").loc["primary"]


def test_hand_calculated_two_session_example_matches_independent_arithmetic():
    predictions = _predictions(
        [DAY_A, DAY_B], signals=[True, False], actuals=[True, True],
    )
    bars = [_bar("XYZ", DAY_A, 100, 99), _bar("XYZ", DAY_B, 98, 105)]

    result = _run(predictions, bars, config=_config("XYZ", 1_001, start=DAY_A, end=DAY_B))
    primary = _primary(result)

    # Independent hand calculation: $1,001 funds exactly 10 shares at $100
    # with a 0.10% entry cost ($1). The strategy exits at $99; the benchmark
    # exits its 10 shares at $105 on the final date.
    expected_strategy = 10 * 99 * 0.999
    expected_benchmark = 10 * 105 * 0.999
    expected_strategy_return = (expected_strategy - 1_001) / 1_001
    expected_benchmark_return = (expected_benchmark - 1_001) / 1_001

    assert result.complete
    assert primary.strategy_ending_value == pytest.approx(989.01)
    assert primary.benchmark_ending_value == pytest.approx(1_048.95)
    assert primary.strategy_transaction_costs == pytest.approx(1.99)
    assert primary.benchmark_transaction_costs == pytest.approx(2.05)
    assert primary.scored_predictions == 2
    assert primary.correct_predictions == 1
    assert primary.directional_accuracy == pytest.approx(0.50)
    assert primary.strategy_net_return == pytest.approx(expected_strategy_return)
    assert primary.strategy_net_return == pytest.approx(-0.011978021978)
    assert primary.benchmark_net_return == pytest.approx(expected_benchmark_return)
    assert primary.benchmark_net_return == pytest.approx(0.047902097902)
    assert primary.excess_return_percentage_points == pytest.approx(-5.988011988)
    assert primary.completed_trades == 1
    assert result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY), "shares"].iloc[0] == pytest.approx(10)


def test_profitable_up_prediction_records_a_winning_intraday_trade():
    predictions = _predictions([DAY_A], actuals=[True])
    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 110)])
    primary = _primary(result)

    assert primary.completed_trades == 1
    assert primary.winning_trades == 1
    assert primary.losing_trades == primary.break_even_trades == 0
    assert primary.trade_win_rate == pytest.approx(1.0)
    assert primary.strategy_net_profit_loss > 0
    assert bool(result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY), "correct"].iloc[0])


def test_losing_up_prediction_records_a_losing_trade():
    predictions = _predictions([DAY_A], signals=[True], actuals=[False])
    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 90)])
    primary = _primary(result)

    assert primary.completed_trades == 1
    assert primary.winning_trades == 0
    assert primary.losing_trades == 1
    assert primary.trade_win_rate == pytest.approx(0.0)
    assert primary.strategy_net_profit_loss < 0
    assert primary.correct_predictions == 0


def test_not_up_signal_stays_in_cash_without_strategy_transaction_costs():
    predictions = _predictions([DAY_A], signals=[False], actuals=[False])
    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 110)])
    primary = _primary(result)

    assert primary.strategy_ending_value == pytest.approx(1_001)
    assert primary.strategy_transaction_costs == pytest.approx(0)
    assert primary.completed_trades == 0
    assert primary.trade_win_rate is None
    assert result.trade_ledger.empty


def test_correct_direction_can_still_lose_money_and_accuracy_differs_from_trade_win_rate():
    # The target close rises from the previous close (90 to 95), but falls
    # from the executable open (100 to 95), so the Up call is correct and loses.
    predictions = _predictions([DAY_A, DAY_B], signals=[True, False], actuals=[True, False])
    bars = [_bar("XYZ", DAY_A, 100, 95), _bar("XYZ", DAY_B, 95, 95)]
    result = _run(predictions, bars, config=_config("XYZ", 1_001, start=DAY_A, end=DAY_B))
    primary = _primary(result)

    assert primary.directional_accuracy == pytest.approx(1.0)
    assert primary.correct_predictions == primary.scored_predictions == 2
    assert primary.completed_trades == 1
    assert primary.trade_win_rate == pytest.approx(0.0)
    assert primary.strategy_net_profit_loss < 0


def test_affordable_fractional_shares_include_each_side_cost():
    capital = 1_000.25
    rate = 0.001
    predictions = _predictions([DAY_A])
    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 105)],
                  config=_config("XYZ", capital, transaction_cost_rate=rate))
    trade = result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY)].iloc[0]

    independently_calculated_shares = capital / (100 * (1 + rate))
    assert trade.shares == pytest.approx(independently_calculated_shares)
    assert trade.shares % 1 != pytest.approx(0)
    assert trade.entry_gross + trade.entry_cost == pytest.approx(capital)
    assert trade.entry_cost == pytest.approx(trade.entry_gross * rate)
    assert trade.exit_cost == pytest.approx(trade.exit_gross * rate)


def test_multiple_stocks_receive_equal_allocations_and_share_costs_are_separate():
    predictions = _predictions([DAY_A, DAY_A], tickers=["AAA", "BBB"],
                               signals=[True, True], actuals=[True, False])
    snapshots = [
        _snapshot("AAA", [_bar("AAA", DAY_A, 100, 110)]),
        _snapshot("BBB", [_bar("BBB", DAY_A, 50, 45)]),
    ]
    config = ProfitabilityConfig(
        starting_capital=2_000, allocations={"AAA": 1_000, "BBB": 1_000},
        primary_model=PRIMARY, comparison_model=COMPARISON,
        start_date=DAY_A, end_date=DAY_A,
    )

    result = run_profitability(predictions, snapshots, config)
    primary = _primary(result)
    trades = result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY)].set_index("ticker")

    assert set(trades.index) == {"AAA", "BBB"}
    assert trades.loc["AAA", "entry_gross"] + trades.loc["AAA", "entry_cost"] == pytest.approx(1_000)
    assert trades.loc["BBB", "entry_gross"] + trades.loc["BBB", "entry_cost"] == pytest.approx(1_000)
    assert primary.starting_capital == pytest.approx(2_000)
    assert primary.strategy_ending_value == pytest.approx(
        trades.loc["AAA", "cash_after"] + trades.loc["BBB", "cash_after"]
    )


def test_compounding_stays_within_each_stock_allocation_and_trades_do_not_overlap():
    predictions = _predictions([DAY_A, DAY_B, DAY_A, DAY_B], tickers=["AAA", "AAA", "BBB", "BBB"],
                               signals=[True, True, False, False], actuals=[True] * 4)
    snapshots = [
        _snapshot("AAA", [_bar("AAA", DAY_A, 100, 110), _bar("AAA", DAY_B, 110, 121)]),
        _snapshot("BBB", [_bar("BBB", DAY_A, 100, 90), _bar("BBB", DAY_B, 90, 80)]),
    ]
    config = ProfitabilityConfig(
        starting_capital=2_000, allocations={"AAA": 1_000, "BBB": 1_000},
        primary_model=PRIMARY, comparison_model=COMPARISON,
        start_date=DAY_A, end_date=DAY_B,
    )

    result = run_profitability(predictions, snapshots, config)
    trades = result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY)]
    aaa = trades.loc[trades.ticker.eq("AAA")].sort_values("target_date")
    bbb_daily = result.daily_portfolio.loc[result.daily_portfolio.model.eq(PRIMARY)]

    first_ending = (1_000 / (100 * 1.001)) * 110 * 0.999
    second_ending = (first_ending / (110 * 1.001)) * 121 * 0.999
    assert len(aaa) == 2
    assert aaa.iloc[1].cash_before == pytest.approx(aaa.iloc[0].cash_after)
    assert aaa.iloc[1].cash_after == pytest.approx(second_ending)
    assert aaa.iloc[0].cash_after == pytest.approx(first_ending)
    assert (aaa.target_date == [DAY_A, DAY_B]).all()
    assert bbb_daily["BBB_cash"].to_list() == pytest.approx([1_000, 1_000])


def test_single_session_buy_and_hold_charges_entry_and_final_sale_once():
    predictions = _predictions([DAY_A])
    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 105)])
    benchmark = result.benchmark_performance.loc[
        result.benchmark_performance.model.eq(PRIMARY)
    ].iloc[0]

    shares = 1_001 / (100 * 1.001)
    expected_ending = shares * 105 * 0.999
    expected_costs = shares * 100 * 0.001 + shares * 105 * 0.001
    assert benchmark.ending_value == pytest.approx(expected_ending)
    assert benchmark.total_transaction_costs == pytest.approx(expected_costs)


def test_missing_open_bar_keeps_strategy_cash_but_makes_benchmark_incomplete():
    predictions = _predictions([DAY_A])
    # No first-day bar means no valid entry price; only the next day's bar is present.
    result = _run(predictions, [_bar("XYZ", DAY_B, 100, 105)],
                  config=_config("XYZ", 1_001, start=DAY_A, end=DAY_B))
    primary = _primary(result)
    record = result.prediction_records.loc[
        result.prediction_records.model.eq(PRIMARY)
    ].iloc[0]

    assert not bool(record.trading_eligible)
    assert "missing_entry_price" in record.exclusion_reason
    assert primary.strategy_ending_value == pytest.approx(1_001)
    assert primary.benchmark_ending_value is None
    assert not result.complete
    assert result.trade_ledger.empty


def test_missing_opening_price_means_no_strategy_entry():
    predictions = _predictions([DAY_A])
    bar_with_missing_open = Bar("XYZ", DAY_A, float("nan"), 106, 99, 105, 100)
    result = _run(predictions, [bar_with_missing_open])
    primary = _primary(result)
    record = result.prediction_records.loc[
        result.prediction_records.model.eq(PRIMARY)
    ].iloc[0]

    assert not bool(record.trading_eligible)
    assert "invalid_price" in record.exclusion_reason
    assert primary.strategy_transaction_costs == pytest.approx(0)
    assert primary.strategy_ending_value == pytest.approx(1_001)
    assert result.trade_ledger.empty


def test_missing_or_invalid_close_flags_returns_incomplete_instead_of_inventing_value():
    predictions = _predictions([DAY_A])
    bar_with_missing_close = _bar("XYZ", DAY_A, 100, float("nan"))
    result = _run(predictions, [bar_with_missing_close])
    primary = _primary(result)

    assert not result.complete
    assert primary.strategy_ending_value is None
    assert primary.strategy_net_return is None
    assert primary.benchmark_ending_value is None
    assert "invalid_price" in result.prediction_records.loc[
        result.prediction_records.model.eq(PRIMARY), "exclusion_reason"
    ].iloc[0]
    assert result.incomplete_reasons


def test_unresolved_exit_locks_affected_ticker_but_not_other_allocations():
    predictions = _predictions(
        [DAY_A, DAY_B, DAY_A, DAY_B],
        tickers=["AAA", "AAA", "BBB", "BBB"],
        signals=[True, True, True, True],
        actuals=[True, False, True, True],
    )
    bars = [
        _bar("AAA", DAY_A, 100, float("nan")),
        _bar("AAA", DAY_B, 100, 110),
        _bar("BBB", DAY_A, 100, 105),
        _bar("BBB", DAY_B, 105, 110),
    ]
    config = ProfitabilityConfig(
        starting_capital=2_000, allocations={"AAA": 1_000, "BBB": 1_000},
        primary_model=PRIMARY, comparison_model=COMPARISON,
        start_date=DAY_A, end_date=DAY_B,
    )
    result = run_profitability(
        predictions,
        [_snapshot("AAA", bars[:2]), _snapshot("BBB", bars[2:])],
        config,
    )

    primary_trades = result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY)]
    aaa_trades = primary_trades.loc[primary_trades.ticker.eq("AAA")]
    bbb_trades = primary_trades.loc[primary_trades.ticker.eq("BBB")]
    primary = _primary(result)

    assert aaa_trades.status.to_list() == ["incomplete_exit"]
    assert aaa_trades.iloc[0].target_date == DAY_A
    assert aaa_trades.iloc[0].shares == pytest.approx(1_000 / (100 * 1.001))
    assert aaa_trades.iloc[0].entry_cost == pytest.approx(aaa_trades.iloc[0].entry_gross * 0.001)
    assert bbb_trades.target_date.to_list() == [DAY_A, DAY_B]
    assert bbb_trades.status.eq("completed").all()
    assert primary.strategy_ending_value is None
    assert primary.strategy_net_return is None
    assert not bool(primary.complete)
    daily = result.daily_portfolio.loc[
        result.daily_portfolio.model.eq(PRIMARY) & result.daily_portfolio.date.eq(DAY_B)
    ].iloc[0]
    assert pd.isna(daily.AAA_cash)
    assert daily.BBB_cash == pytest.approx(bbb_trades.iloc[-1].cash_after)


def test_invalid_exit_bar_after_valid_entry_also_locks_ticker_allocation():
    predictions = _predictions([DAY_A, DAY_B], signals=[True, True])
    invalid_exit = Bar("XYZ", DAY_A, 100, 106, 99, 200, 100)
    next_session = _bar("XYZ", DAY_B, 100, 110)
    result = _run(predictions, [invalid_exit, next_session],
                  config=_config("XYZ", 1_001, start=DAY_A, end=DAY_B))
    primary_trades = result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY)]
    primary = _primary(result)

    assert primary_trades.status.to_list() == ["incomplete_exit"]
    assert primary_trades.iloc[0].target_date == DAY_A
    assert primary.strategy_ending_value is None
    assert not bool(primary.complete)


@pytest.mark.parametrize(
    ("available_models", "missing_role"),
    [
        (("logistic_regime", COMPARISON), "primary"),
        ((PRIMARY, "forest_standard"), "comparison"),
    ],
    ids=("missing-primary-does-not-select-another-logistic", "missing-comparison-does-not-select-forest-variant"),
)
def test_unavailable_configured_model_fails_instead_of_substituting(
    available_models, missing_role,
):
    predictions = _predictions([DAY_A], models=available_models)
    config = ProfitabilityConfig(
        starting_capital=1_001, allocations={"XYZ": 1_001},
        primary_model=PRIMARY, comparison_model=COMPARISON,
        start_date=DAY_A, end_date=DAY_A,
    )

    requested = PRIMARY if missing_role == "primary" else COMPARISON
    available = ", ".join(sorted(available_models))
    with pytest.raises(ValueError, match=f"{missing_role}.*{requested}.*{available}"):
        _run(predictions, [_bar("XYZ", DAY_A, 100, 105)], config=config)


def test_exact_configured_model_identifiers_are_used():
    primary_model = "logistic-v7"
    comparison_model = "forest-v3"
    predictions = _predictions([DAY_A], models=(primary_model, comparison_model))
    config = ProfitabilityConfig(
        starting_capital=1_001, allocations={"XYZ": 1_001},
        primary_model=primary_model, comparison_model=comparison_model,
        start_date=DAY_A, end_date=DAY_A,
    )

    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 105)], config=config)

    assert set(result.summary.model) == {primary_model, comparison_model}
    assert set(result.summary.role) == {"primary", "comparison"}


def test_mixed_sources_are_separate_even_for_the_same_ticker_and_session():
    historical = _predictions([DAY_A], source="historical_reconstruction")
    opening = sessions(DAY_A, DAY_A).loc[DAY_A, "opens_at"].to_pydatetime()
    live = _predictions(
        [DAY_A], source="live_forecast", issued_at=opening - timedelta(minutes=1),
    )
    predictions = pd.concat([historical, live], ignore_index=True)
    config = _config("XYZ", 1_001, run_label="SYNTHETIC DRY RUN — TEST FIXTURE")

    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 105)], config=config)

    assert set(result.summary.source_type) == {"historical_reconstruction", "live_forecast"}
    assert len(result.summary) == 4
    assert result.summary.scored_predictions.to_list() == [1, 1, 1, 1]
    assert result.summary.run_label.eq("SYNTHETIC DRY RUN — TEST FIXTURE").all()
    assert set(result.daily_portfolio.source_type) == {"historical_reconstruction", "live_forecast"}
    assert set(result.benchmark_daily.source_type) == {"historical_reconstruction", "live_forecast"}
    assert set(result.benchmark_performance.source_type) == {
        "historical_reconstruction", "live_forecast",
    }
    assert result.prediction_records.run_label.eq("SYNTHETIC DRY RUN — TEST FIXTURE").all()
    assert result.trade_ledger.run_label.eq("SYNTHETIC DRY RUN — TEST FIXTURE").all()
    primary_trades = result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY)]
    assert set(primary_trades.source_type) == {"historical_reconstruction", "live_forecast"}
    assert primary_trades.cash_before.to_list() == pytest.approx([1_001, 1_001])


def test_scorecard_counts_scored_dates_and_unavailable_outcomes():
    predictions = _predictions([DAY_A, DAY_B], actuals=[True, None], signals=[True, False])
    result = _run(
        predictions,
        [_bar("XYZ", DAY_A, 100, 105), _bar("XYZ", DAY_B, 105, 105)],
        config=_config("XYZ", 1_001, start=DAY_A, end=DAY_B),
    )
    primary = _primary(result)

    assert primary.sample_size == 2
    assert primary.eligible_predictions == 2
    assert primary.scored_predictions == 1
    assert primary.correct_predictions == 1
    assert primary.incorrect_predictions == 0
    assert primary.scored_start_date == DAY_A
    assert primary.scored_end_date == DAY_A
    assert primary.unknown_outcomes == 1
    assert pd.isna(primary.pending_outcomes)
    assert pd.isna(primary.missing_outcomes)


def test_duplicate_primary_predictions_are_rejected():
    predictions = _predictions([DAY_A])
    duplicate = pd.concat([predictions, predictions.loc[predictions.model.eq(PRIMARY)]], ignore_index=True)

    with pytest.raises(ValueError, match="Duplicate prediction"):
        _run(duplicate, [_bar("XYZ", DAY_A, 100, 105)])


@pytest.mark.parametrize(
    ("issued_offset", "eligible"),
    [(-1, True), (0, False), (1, False)],
    ids=("before-open", "at-open", "after-open"),
)
def test_live_forecast_must_be_issued_strictly_before_target_open(issued_offset, eligible):
    opening = sessions(DAY_A, DAY_A).loc[DAY_A, "opens_at"].to_pydatetime()
    issued = opening + timedelta(seconds=issued_offset)
    predictions = _predictions([DAY_A], source="live_forecast", issued_at=issued)
    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 105)])

    records = result.prediction_records
    assert records.timing_eligible.eq(eligible).all()
    assert records.source_type.eq("live_forecast").all()
    if eligible:
            primary_trades = result.trade_ledger.loc[result.trade_ledger.model.eq(PRIMARY)]
            assert len(primary_trades) == 1
    else:
        assert "issued_at_or_after_target_open" in ";".join(result.exclusions.reason.astype(str))


def test_historical_reconstruction_stays_distinct_from_live_forecast():
    historical = _predictions([DAY_A])
    live = _predictions([DAY_A], source="live_forecast",
                        issued_at=sessions(ORIGIN, ORIGIN).loc[ORIGIN, "available_at"].to_pydatetime()
                        + timedelta(seconds=1))
    bars = [_bar("XYZ", DAY_A, 100, 105)]

    historical_result = _run(historical, bars)
    live_result = _run(live, bars)

    assert historical_result.prediction_records.source_type.eq("historical_reconstruction").all()
    assert live_result.prediction_records.source_type.eq("live_forecast").all()
    assert historical_result.complete and live_result.complete


def test_buy_and_hold_adjusts_shares_once_for_a_forward_split():
    split_day = DAY_B
    bars = [
        _bar("XYZ", DAY_A, 100, 100),
        _bar("XYZ", DAY_B, 50, 55),
        _bar("XYZ", DAY_C, 55, 60),
    ]
    split = Split("synthetic-two-for-one", "XYZ", split_day, split_day, 2.0)
    predictions = _predictions([DAY_A, DAY_B, DAY_C], signals=[False] * 3, actuals=[False] * 3)
    result = _run(predictions, bars, splits=[split],
                  config=_config("XYZ", 1_001, start=DAY_A, end=DAY_C))
    benchmark = result.benchmark_performance.loc[
        result.benchmark_performance.model.eq(PRIMARY)
    ].iloc[0]

    initial_shares = 1_001 / (100 * 1.001)
    expected_final_value = initial_shares * 2 * 60 * 0.999
    assert benchmark.ending_value == pytest.approx(expected_final_value)
    assert result.complete


def test_low_confidence_band_is_inclusive_and_missing_threshold_is_reported():
    probabilities = {
        PRIMARY: [0.50, 0.60, 0.5001, 0.5999, 0.4999, 0.6001],
        COMPARISON: [0.50] * 6,
    }
    thresholds = {
        PRIMARY: [0.55] * 6,
        COMPARISON: [None] * 6,
    }
    days = [DAY_A, DAY_B, DAY_C, DAY_D, DAY_E, DAY_F]
    predictions = _predictions(days, signals=[False] * 6, actuals=[False] * 6,
                               probabilities=probabilities, thresholds=thresholds)
    bars = [_bar("XYZ", day, 100, 100) for day in days]
    result = _run(predictions, bars, config=_config("XYZ", 1_001, start=DAY_A, end=DAY_F))

    primary_rows = result.prediction_records.loc[
        result.prediction_records.model.eq(PRIMARY)
    ].sort_values("target_date")
    assert primary_rows.low_confidence.to_list() == [True, True, True, True, False, False]
    groups = result.low_confidence.loc[result.low_confidence.model.eq(COMPARISON)].set_index("confidence_group")
    assert groups.loc["threshold_unavailable", "prediction_count"] == 6
    assert groups.loc["threshold_unavailable", "scored_predictions"] == 6


def test_profitability_and_outperformance_conditions_are_independent():
    # One intraday winner followed by an unheld overnight collapse beats buy-and-hold.
    predictions = _predictions([DAY_A, DAY_B], signals=[True, False], actuals=[True, False])
    bars = [_bar("XYZ", DAY_A, 100, 110), _bar("XYZ", DAY_B, 200, 50)]
    result = _run(predictions, bars, config=_config("XYZ", 1_001, start=DAY_A, end=DAY_B))
    primary = _primary(result)
    assert primary.positive_return_condition
    assert primary.benchmark_outperformance_condition
    assert primary.overall_result

    # Staying in cash is better than a collapsing benchmark, but a zero return
    # does not satisfy the strictly-positive strategy condition.
    no_calls = _predictions([DAY_A], signals=[False], actuals=[False])
    declining = _run(no_calls, [_bar("XYZ", DAY_A, 100, 50)])
    declining_primary = _primary(declining)
    assert not declining_primary.positive_return_condition
    assert declining_primary.benchmark_outperformance_condition
    assert not declining_primary.overall_result


def test_positive_strategy_can_still_underperform_the_same_period_benchmark():
    predictions = _predictions([DAY_A, DAY_B], signals=[True, False], actuals=[True, True])
    bars = [_bar("XYZ", DAY_A, 100, 102), _bar("XYZ", DAY_B, 100, 150)]
    result = _run(predictions, bars, config=_config("XYZ", 1_001, start=DAY_A, end=DAY_B))
    primary = _primary(result)

    assert primary.positive_return_condition
    assert not primary.benchmark_outperformance_condition
    assert not primary.overall_result


def test_prediction_without_outcome_is_excluded_from_accuracy_but_not_silently_dropped():
    predictions = _predictions([DAY_A], actuals=[None])
    result = _run(predictions, [_bar("XYZ", DAY_A, 100, 105)])
    primary = _primary(result)

    assert primary.scored_predictions == 0
    assert primary.directional_accuracy is None
    assert primary.unscored_predictions == 1
    assert "outcome_unavailable" in ";".join(result.exclusions.reason.astype(str))
