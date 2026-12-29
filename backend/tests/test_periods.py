"""Month math (app/periods.py). Pure functions: no database."""

from datetime import date

import pytest

from app.periods import add_months, current_month, payday


@pytest.mark.parametrize(
    ("month", "count", "expected"),
    [
        (date(2026, 12, 1), 1, date(2027, 1, 1)),  # into the next year
        (date(2027, 1, 1), -1, date(2026, 12, 1)),  # back into the previous year
        (date(2026, 10, 1), 17, date(2028, 3, 1)),  # an 18-month plan's last month
        (date(2026, 5, 1), 0, date(2026, 5, 1)),
        (date(2026, 5, 1), -24, date(2024, 5, 1)),
    ],
)
def test_add_months(month: date, count: int, expected: date) -> None:
    assert add_months(month, count) == expected


def test_current_month_is_a_first_day() -> None:
    assert current_month("America/Mexico_City").day == 1


@pytest.mark.parametrize(
    ("month", "half", "expected"),
    [
        (date(2026, 12, 1), 1, date(2026, 12, 15)),
        (date(2026, 12, 1), 2, date(2026, 12, 31)),
        (date(2027, 2, 1), 2, date(2027, 2, 28)),
        (date(2028, 2, 1), 2, date(2028, 2, 29)),  # leap year
    ],
)
def test_payday(month: date, half: int, expected: date) -> None:
    assert payday(month, half) == expected
