"""U.S. equity session dates and the daily data publication cutoff."""

from datetime import date, datetime, time, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

import exchange_calendars as calendars
import pandas as pd


NEW_YORK = ZoneInfo("America/New_York")
PUBLICATION_TIME = time(20, 15)


@lru_cache(maxsize=8)
def _calendar(first_year: int, last_year: int):
    return calendars.get_calendar(
        "XNYS", start=date(first_year, 1, 1), end=date(last_year, 12, 31)
    )


def sessions(start: date, end: date) -> pd.DataFrame:
    """Return an inclusive session schedule with UTC times and New York date keys."""
    if start > end:
        raise ValueError("Start date must be on or before end date.")

    calendar = _calendar(start.year, end.year)
    schedule = calendar.schedule.loc[str(start):str(end), ["open", "close"]].copy()
    schedule.columns = ["opens_at", "closes_at"]
    schedule.index = pd.Index(schedule.index.date, name="session")
    schedule["available_at"] = pd.to_datetime(
        [datetime.combine(day, PUBLICATION_TIME, NEW_YORK) for day in schedule.index], utc=True
    )
    return schedule


def utc_time(now: datetime) -> datetime:
    if now.utcoffset() is None:
        raise ValueError("The observation time must include a timezone.")
    return now.astimezone(timezone.utc)


def completed_sessions(schedule: pd.DataFrame, now: datetime) -> pd.DataFrame:
    """A completed bar must also have passed the publication cutoff."""
    at = utc_time(now)
    return schedule.loc[(schedule["closes_at"] <= at) & (schedule["available_at"] <= at)]
