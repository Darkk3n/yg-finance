"""Pieces shared by incomes and recurring expenses: how often they repeat, and month columns."""

import enum

from sqlalchemy import CheckConstraint, Enum


class RecurrenceKind(enum.StrEnum):
    """Postgres enum `recurrence_kind` (DATA_MODEL §3)."""

    EVERY_PAY_PERIOD = "every_pay_period"  # "Cada quincena": both halves of every month
    MONTHLY = "monthly"  # "Mensual": once a month, in `pay_half`
    ONE_TIME = "one_time"  # "Una vez": only (start_month, pay_half)


# One column type for both tables, so the Postgres enum is created once and shared.
RECURRENCE_KIND = Enum(
    RecurrenceKind,
    name="recurrence_kind",
    values_callable=lambda members: [member.value for member in members],
)


def first_of_month(column: str) -> CheckConstraint:
    """Month columns store the first day of the month (DATA_MODEL §2.1)."""
    return CheckConstraint(f"EXTRACT(DAY FROM {column}) = 1", name=f"{column}_first_of_month")


def recurrence_checks() -> list[CheckConstraint]:
    """The rules both tables share (DATA_MODEL §5 validation rules)."""
    return [
        CheckConstraint("pay_half IN (1, 2)", name="pay_half"),
        first_of_month("start_month"),
        first_of_month("end_month"),
        CheckConstraint("end_month IS NULL OR end_month >= start_month", name="end_after_start"),
        # Monthly and one-time items happen in one quincena, so they need it; every-quincena
        # items happen in both, so they have none.
        CheckConstraint(
            "(recurrence = 'every_pay_period') = (pay_half IS NULL)", name="pay_half_by_recurrence"
        ),
        # A one-time item is a single month. `IS NOT DISTINCT FROM` treats NULL as a value: with
        # `=`, a NULL end_month would make the check NULL, and a CHECK only refuses false.
        CheckConstraint(
            "recurrence <> 'one_time' OR end_month IS NOT DISTINCT FROM start_month",
            name="one_time_single_month",
        ),
    ]
