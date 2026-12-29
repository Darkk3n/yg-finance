"""Calendar math for months and quincenas (DATA_MODEL §2.1: a month is stored as its first day)."""

from calendar import monthrange
from datetime import date, datetime
from zoneinfo import ZoneInfo


def add_months(month: date, count: int) -> date:
    """The first day of the month `count` months after `month` (negative goes back)."""
    # Count months from year 0, shift, then split back into year and month. `divmod(a, b)`
    # returns `(a // b, a % b)` in one call; `//` is integer division (C#'s `/` on ints).
    year, month_index = divmod(month.year * 12 + month.month - 1 + count, 12)
    return date(year, month_index + 1, 1)


def payday(month: date, half: int) -> date:
    """The day a quincena is paid: the 15th (half 1) or the month's last day (half 2)."""
    # monthrange returns (weekday of the 1st, number of days) ≈ DateTime.DaysInMonth.
    return month.replace(day=15 if half == 1 else monthrange(month.year, month.month)[1])


def today(timezone: str) -> date:
    """Today in the household's time zone, never UTC (API.md §6): on Dec 31 at 8 p.m. in Mexico
    City it is already January in UTC."""
    return datetime.now(ZoneInfo(timezone)).date()


def current_month(timezone: str) -> date:
    """This month in the household's time zone."""
    return today(timezone).replace(day=1)
