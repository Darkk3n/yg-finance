"""Installment plan math (app/installments.py). Pure functions: no database, any "today"."""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from app.installments import charges_installment_in, plan_progress
from app.models import InstallmentPlan


def mac(**overrides: Any) -> InstallmentPlan:
    """The example of DATA_MODEL §6.4: 18 × 1,388.83 from Oct 2026 to Mar 2028."""
    fields: dict[str, Any] = {
        "installment_count": 18,
        "installment_amount": Decimal("1388.83"),
        "first_charge_month": date(2026, 10, 1),
    }
    return InstallmentPlan(**{**fields, **overrides})


@pytest.mark.parametrize(
    ("today", "pay_half", "charges_done"),
    [
        (date(2026, 9, 30), 1, 0),  # not started
        (date(2026, 10, 15), 1, 0),  # on the payday it is still due
        (date(2026, 10, 16), 1, 1),
        (date(2026, 10, 16), 2, 0),  # the same day, on a card paid at the end of the month
        (date(2026, 10, 31), 2, 0),
        (date(2026, 11, 1), 2, 1),
        (date(2028, 3, 15), 1, 17),
        (date(2028, 3, 16), 1, 18),
        (date(2035, 1, 1), 1, 18),  # never more than the plan has
    ],
)
def test_charges_done(today: date, pay_half: int, charges_done: int) -> None:
    progress = plan_progress(mac(), pay_half, today)
    assert progress.charges_done == charges_done
    assert progress.remaining_count == 18 - charges_done
    assert progress.is_ended is (charges_done == 18)


def test_remaining_amount_of_the_data_model_example() -> None:
    progress = plan_progress(mac(), 1, date(2026, 12, 6))
    assert progress.remaining_count == 16
    assert progress.remaining_amount == Decimal("22221.28")
    assert progress.next_charge_month == date(2026, 12, 1)
    assert progress.last_month == date(2028, 3, 1)


def test_a_bank_quote_replaces_the_remaining_amount_until_the_end() -> None:
    quoted = mac(payoff_amount_override=Decimal("20000.00"))
    assert plan_progress(quoted, 1, date(2026, 12, 6)).remaining_amount == Decimal("20000.00")
    assert plan_progress(quoted, 1, date(2028, 4, 1)).remaining_amount == 0


def test_paid_off_plan() -> None:
    plan = mac(paid_off_month=date(2026, 12, 1), payoff_amount_override=Decimal("22221.28"))

    before = plan_progress(plan, 1, date(2026, 12, 6))
    assert (before.remaining_count, before.remaining_amount) == (0, 0)
    assert before.next_charge_month is None
    assert before.charges_done == 2
    assert not before.is_ended  # the payoff itself hasn't been paid yet

    after = plan_progress(plan, 1, date(2027, 6, 1))
    assert after.charges_done == 3  # October, November and the payoff
    assert after.is_ended
    assert after.last_month == date(2028, 3, 1)  # the contract's, unchanged


def test_months_that_charge_an_installment() -> None:
    plan = mac()
    assert not charges_installment_in(plan, date(2026, 9, 1))
    assert charges_installment_in(plan, date(2026, 10, 1))
    assert charges_installment_in(plan, date(2028, 3, 1))
    assert not charges_installment_in(plan, date(2028, 4, 1))

    paid_off = mac(paid_off_month=date(2027, 1, 1))
    assert charges_installment_in(paid_off, date(2026, 12, 1))
    assert not charges_installment_in(paid_off, date(2027, 1, 1))  # the payoff replaces it
