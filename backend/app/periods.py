"""Calendar math for months (DATA_MODEL §2.1: a month is stored as its first day)."""

from datetime import date, datetime
from zoneinfo import ZoneInfo


def add_months(month: date, count: int) -> date:
    """The first day of the month `count` months after `month` (negative goes back)."""
    # Count months from year 0, shift, then split back into year and month. `divmod(a, b)`
    # returns `(a // b, a % b)` in one call; `//` is integer division (C#'s `/` on ints).
    year, month_index = divmod(month.year * 12 + month.month - 1 + count, 12)
    return date(year, month_index + 1, 1)


def current_month(timezone: str) -> date:
    """This month in the household's time zone, never UTC (API.md §6): on Dec 31 at 8 p.m. in
    Mexico City it is already January in UTC."""
    return datetime.now(ZoneInfo(timezone)).date().replace(day=1)
