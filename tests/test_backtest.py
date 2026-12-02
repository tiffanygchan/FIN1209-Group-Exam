from datetime import date, datetime, timezone

import pandas as pd
import pytest

from quantsight.backtest import (
    BENCHMARK_END,
    BENCHMARK_ORIGIN,
    BENCHMARK_START,
    BacktestEngine,
    ForecastUnavailable,
    issue_forecast,
)
from quantsight.models import BASELINE_NAMES, MODEL_NAMES


@pytest.fixture(scope="module")
def engine(model_frame):
    return BacktestEngine(model_frame, ticker="AAPL", snapshot_id="fixture")


def test_filter_preserves_the_same_monthly_fit_and_outcomes(engine):
    earlier = date(2026, 11, 2)
    middle = date(2026, 11, 16)
    end = date(2026, 12, 2)
    wide = engine.replay(earlier, end)
    narrow = engine.replay(middle, end)
    pd.testing.assert_frame_equal(wide.loc[wide.target_date.ge(middle)].reset_index(drop=True), narrow)
    assert len(narrow) and wide.target_date.min() == earlier
    assert set(wide.model) == set(MODEL_NAMES + BASELINE_NAMES)
    pending = wide.loc[wide.target_date.eq(end)]
    assert len(pending) == 8 and pending.actual_up.isna().all() and pending.correct.isna().all()
    assert wide.loc[wide.actual_up.notna(), "target_date"].max() == date(2026, 12, 1)
    assert date(2026, 11, 26) not in set(wide.target_date)
    assert (wide.fit_cutoff <= wide.origin_date).all()
    assert wide.selection_cutoff.eq(BENCHMARK_ORIGIN).all()


def test_final_benchmark_outcomes_do_not_change_predictions_or_selection(engine, model_frame):
    original = engine.benchmark()
    modified = model_frame.copy()
    final = modified.target_date.between(BENCHMARK_START, BENCHMARK_END)
    modified.loc[final, "actual_up"] = ~modified.loc[final, "actual_up"]
    changed_engine = BacktestEngine(modified, ticker="AAPL", snapshot_id="other-fixture")
    changed = changed_engine.benchmark()
    columns = ["origin_date", "target_date", "model", "selected", "predicted_up", "probability_up",
               "fit_cutoff", "selection_cutoff"]
    pd.testing.assert_frame_equal(original[columns], changed[columns])
    assert engine.benchmark_selection == changed_engine.benchmark_selection
    assert original.fit_cutoff.eq(BENCHMARK_ORIGIN).all()
    assert original.target_date.agg(["min", "max"]).to_list() == [BENCHMARK_START, BENCHMARK_END]
    assert original.correct.eq(~changed.correct).all()


def test_live_record_is_immutable_and_late_first_issuance_is_refused(tmp_path, engine, model_frame):
    before_open = datetime(2026, 12, 2, 13, tzinfo=timezone.utc)
    after_open = datetime(2026, 12, 2, 16, tzinfo=timezone.utc)
    database = tmp_path / "forecasts.sqlite"
    first = engine.issue(now=before_open, database=database)
    assert first.target_date == date(2026, 12, 2)
    assert first.issued_at == before_open and first.explanation
    updated = model_frame.copy()
    updated.loc[first.origin_date, "actual_up"] = not first.predicted_up
    updated.loc[first.origin_date, "rsi_14"] = 5.0
    again = issue_forecast(updated, ticker="AAPL", now=after_open, snapshot_id="new-fixture",
                           database=database)
    assert first == again
    with pytest.raises(ForecastUnavailable, match="already opened"):
        issue_forecast(updated, ticker="AAPL", now=after_open, snapshot_id="new-fixture",
                       database=tmp_path / "empty.sqlite")


def test_reversed_or_ineligible_ranges_are_handled(engine):
    with pytest.raises(ValueError, match="Start date"):
        engine.replay(date(2026, 12, 1), date(2026, 11, 1))
    assert engine.replay(date(2016, 1, 4), date(2016, 1, 6)).empty
