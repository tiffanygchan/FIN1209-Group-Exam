from datetime import date, datetime, timezone

import pytest

from quantsight.sessions import completed_sessions, sessions


def test_thanksgiving_and_early_close_have_exchange_times():
    schedule = sessions(date(2026, 11, 25), date(2026, 11, 29))
    assert list(schedule.index) == [date(2026, 11, 25), date(2026, 11, 27)]
    friday = schedule.loc[date(2026, 11, 27)]
    assert friday.opens_at == datetime(2026, 11, 27, 14, 30, tzinfo=timezone.utc)
    assert friday.closes_at == datetime(2026, 11, 27, 18, tzinfo=timezone.utc)
    assert friday.available_at == datetime(2026, 11, 28, 1, 15, tzinfo=timezone.utc)


def test_publication_cutoff_controls_eligibility():
    schedule = sessions(date(2026, 11, 25), date(2026, 11, 27))
    before = datetime(2026, 11, 28, 1, 14, tzinfo=timezone.utc)
    at = datetime(2026, 11, 28, 1, 15, tzinfo=timezone.utc)
    assert list(completed_sessions(schedule, before).index) == [date(2026, 11, 25)]
    assert list(completed_sessions(schedule, at).index) == list(schedule.index)
    with pytest.raises(ValueError, match="timezone"):
        completed_sessions(schedule, datetime(2026, 11, 28))
