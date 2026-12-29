"""How far along an installment plan is, and what is left to pay (DATA_MODEL §6.2 and §6.4).

Pure functions: the plan, the half its card is paid in and today's date go in, so they can be
tested without a database or a fixed clock.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.models import InstallmentPlan
from app.periods import add_months, payday

ZERO = Decimal("0.00")


@dataclass(frozen=True)
class PlanProgress:
    last_month: date  # of the contract, whether or not it was paid off before
    charges_done: int  # charges whose payday has passed; in a paid-off plan, the payoff is the last
    remaining_count: int
    remaining_amount: Decimal
    next_charge_month: date | None  # None once nothing is left, or when paid off
    is_ended: bool  # its last charge (or its payoff) has been paid


def last_charge_month(first_charge_month: date, installment_count: int) -> date:
    return add_months(first_charge_month, installment_count - 1)


def is_paid(month: date, pay_half: int, today: date) -> bool:
    """Whether that month's charge has been paid. On the payday itself it still counts as due."""
    return payday(month, pay_half) < today


def plan_progress(plan: InstallmentPlan, pay_half: int, today: date) -> PlanProgress:
    """`pay_half` is the card's: a plan is charged in its card's quincena."""
    last_month = last_charge_month(plan.first_charge_month, plan.installment_count)
    final_month = plan.paid_off_month or last_month  # `or`: the first value that isn't None ≈ `??`

    months = [add_months(plan.first_charge_month, i) for i in range(plan.installment_count)]
    # True counts as 1, so summing booleans counts them ≈ months.Count(m => ...).
    charges_done = sum(month <= final_month and is_paid(month, pay_half, today) for month in months)

    paid_off = plan.paid_off_month is not None
    remaining_count = 0 if paid_off else plan.installment_count - charges_done
    if remaining_count == 0:
        remaining_amount = ZERO
    elif plan.payoff_amount_override is not None:
        remaining_amount = plan.payoff_amount_override  # the bank's quote
    else:
        remaining_amount = plan.installment_amount * remaining_count

    return PlanProgress(
        last_month=last_month,
        charges_done=charges_done,
        remaining_count=remaining_count,
        remaining_amount=remaining_amount,
        next_charge_month=months[charges_done] if remaining_count > 0 else None,
        is_ended=is_paid(final_month, pay_half, today),
    )


def charges_installment_in(plan: InstallmentPlan, month: date) -> bool:
    """Whether `month` charges a normal installment (§6.2). The payoff month doesn't: the payoff
    replaces it."""
    last_month = last_charge_month(plan.first_charge_month, plan.installment_count)
    in_plan = plan.first_charge_month <= month <= last_month
    return in_plan and (plan.paid_off_month is None or month < plan.paid_off_month)
