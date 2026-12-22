"""Dates are stored in UTC and worked out in India time."""

import math
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
REMINDER_TIME = time(8, 30)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def local_date(moment: datetime) -> date:
    return moment.astimezone(IST).date()


def check_time_on(day: date, at: time = REMINDER_TIME) -> datetime:
    """The moment a check falls due on a given India date, in UTC.

    Stored check dates always use the standard time, because only their India date counts.
    """
    return datetime.combine(day, at, IST).astimezone(timezone.utc)


def moist_recheck_days(check_interval_days: int) -> int:
    """Wait a quarter of the check interval, rounded up, so slow plants do not ask daily."""
    return math.ceil(check_interval_days / 4)


def moist_check_day(check_interval_days: int, next_check_at: datetime | None, today: date) -> date:
    """The suggested day after a moist check. Checking early never pulls a later date forward."""
    day = today + timedelta(days=moist_recheck_days(check_interval_days))
    return max(day, local_date(next_check_at)) if next_check_at else day
