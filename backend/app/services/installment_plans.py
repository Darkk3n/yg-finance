"""Installment plans ("compras a meses"): list, create, edit, pay off, undo and delete
(DATA_MODEL §5 and §6.4, UI_DESIGN §4.9).

A plan is a fixed contract: edits change it in place, with no amount-change history. Every query
filters by the caller's household (404 otherwise).
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.installments import (
    ZERO,
    PlanProgress,
    charges_installment_in,
    is_paid,
    last_charge_month,
    plan_progress,
)
from app.models import InstallmentPlan, PaymentMethod
from app.services import categories, households, payment_methods


@dataclass(frozen=True)
class PlanWithProgress:
    plan: InstallmentPlan
    progress: PlanProgress


@dataclass(frozen=True)
class PlansSummary:
    remaining_amount: Decimal
    monthly_amount: Decimal
    active_count: int
    monthly_by_card: dict[uuid.UUID, Decimal]


async def list_plans(
    db: AsyncSession, household_id: uuid.UUID
) -> tuple[list[PlanWithProgress], PlansSummary]:
    """Every plan, finished ones included, grouped as the screen shows them (cards by quincena
    then name, plans by name), and the totals of the ones still running."""
    today = await households.today(db, household_id)
    # Selecting two things gives rows of two values, unpacked below as `plan, pay_half`.
    rows = await db.execute(
        select(InstallmentPlan, PaymentMethod.pay_half)
        .join(PaymentMethod, PaymentMethod.id == InstallmentPlan.payment_method_id)
        .where(
            InstallmentPlan.household_id == household_id,
            PaymentMethod.household_id == household_id,
            InstallmentPlan.deleted_at.is_(None),
        )
        .order_by(
            PaymentMethod.pay_half,
            func.lower(PaymentMethod.name),
            func.lower(InstallmentPlan.name),
            InstallmentPlan.first_charge_month,
        )
    )
    items = [
        PlanWithProgress(plan, plan_progress(plan, pay_half, today)) for plan, pay_half in rows
    ]
    return items, _summarize(items, today.replace(day=1))


async def get_plan(
    db: AsyncSession, household_id: uuid.UUID, plan_id: uuid.UUID
) -> PlanWithProgress:
    return await _with_progress(db, await _get(db, household_id, plan_id, lock=False))


async def create_plan(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, fields: dict[str, Any]
) -> PlanWithProgress:
    await _check_references(db, household_id, fields, current=None)
    plan = InstallmentPlan(household_id=household_id, created_by_user_id=user_id, **fields)
    db.add(plan)
    await db.commit()
    return await _with_progress(db, plan)


async def update_plan(
    db: AsyncSession, household_id: uuid.UUID, plan_id: uuid.UUID, changes: dict[str, Any]
) -> PlanWithProgress:
    """Apply a PATCH (only the fields sent). A paid-off plan can be edited while its payoff month
    stays one of its months."""
    plan = await _get(db, household_id, plan_id, lock=True)
    # Every query runs before the first setattr (see recurring_expenses.update_recurring_expense).
    await _check_references(db, household_id, changes, current=plan)
    for field, value in changes.items():
        setattr(plan, field, value)
    await db.commit()
    return await _with_progress(db, plan)


async def pay_off(
    db: AsyncSession, household_id: uuid.UUID, plan_id: uuid.UUID, month: date, amount: Decimal
) -> PlanWithProgress:
    """ "Liquidar": `month` charges `amount` instead of its installment, and later months nothing.
    Doing it again replaces the month and the amount."""
    plan = await _get(db, household_id, plan_id, lock=True)
    last_month = last_charge_month(plan.first_charge_month, plan.installment_count)
    if not plan.first_charge_month <= month <= last_month:
        raise ApiError.invalid_field("month", "out_of_range")
    await _check_card_if_reopened(db, plan, final_month=month)
    plan.paid_off_month = month
    plan.payoff_amount_override = amount
    await db.commit()
    return await _with_progress(db, plan)


async def undo_payoff(db: AsyncSession, household_id: uuid.UUID, plan_id: uuid.UUID) -> None:
    """ "Deshacer liquidación": the plan charges its installments again. The amount goes too: kept
    as a quote, it would stay as the remaining amount while months go by. Nothing to undo is not
    an error (DELETE is idempotent)."""
    plan = await _get(db, household_id, plan_id, lock=True)
    if plan.paid_off_month is None:
        return
    last_month = last_charge_month(plan.first_charge_month, plan.installment_count)
    await _check_card_if_reopened(db, plan, final_month=last_month)
    plan.paid_off_month = None
    plan.payoff_amount_override = None
    await db.commit()


async def delete_plan(db: AsyncSession, household_id: uuid.UUID, plan_id: uuid.UUID) -> None:
    """Soft delete a plan entered by mistake: it also disappears from past quincenas. A paid-off
    plan is kept (DATA_MODEL §5): 409 `installment_plan_paid_off`; undo the payoff first."""
    plan = await _get(db, household_id, plan_id, lock=True)
    if plan.paid_off_month is not None:
        raise ApiError(409, "installment_plan_paid_off")
    plan.deleted_at = datetime.now(UTC)
    await db.commit()


async def _get(
    db: AsyncSession, household_id: uuid.UUID, plan_id: uuid.UUID, *, lock: bool
) -> InstallmentPlan:
    query = select(InstallmentPlan).where(
        InstallmentPlan.id == plan_id,
        InstallmentPlan.household_id == household_id,
        InstallmentPlan.deleted_at.is_(None),
    )
    plan = await db.scalar(query.with_for_update() if lock else query)
    if plan is None:
        raise ApiError(404, "not_found")
    return plan


async def _with_progress(db: AsyncSession, plan: InstallmentPlan) -> PlanWithProgress:
    card = await payment_methods.get_payment_method(db, plan.household_id, plan.payment_method_id)
    today = await households.today(db, plan.household_id)
    return PlanWithProgress(plan, plan_progress(plan, card.pay_half, today))


async def _check_references(
    db: AsyncSession,
    household_id: uuid.UUID,
    sent: dict[str, Any],
    *,
    current: InstallmentPlan | None,
) -> None:
    """Check the person, category and card of a create (`current=None`) or an edit.

    As in recurring expenses, an unchanged reference isn't checked again, so a finished plan keeps
    its archived card and can still be renamed; one that charges again needs an active card.
    """

    def result(field: str) -> Any:
        """The field's value after this change."""
        if field in sent or current is None:
            return sent.get(field)
        return getattr(current, field)

    def changed(field: str) -> bool:
        return field in sent and (current is None or sent[field] != getattr(current, field))

    first_month = result("first_charge_month")
    last_month = last_charge_month(first_month, result("installment_count"))
    paid_off_month = None if current is None else current.paid_off_month
    if paid_off_month is not None:
        # Named after the field that leaves the payoff outside the plan's months.
        if paid_off_month < first_month:
            raise ApiError.invalid_field("first_charge_month", "payoff_outside_plan")
        if paid_off_month > last_month:
            field = "installment_count" if changed("installment_count") else "first_charge_month"
            raise ApiError.invalid_field(field, "payoff_outside_plan")

    responsible_id = result("responsible_user_id")
    if responsible_id is not None and changed("responsible_user_id"):
        await households.check_member(db, household_id, responsible_id, field="responsible_user_id")

    category_id = result("category_id")
    if category_id is not None and changed("category_id"):
        await categories.check_category(db, household_id, category_id, field="category_id")

    card = await payment_methods.find_card(db, household_id, result("payment_method_id"))
    if not card.is_active:
        today = await households.today(db, household_id)
        is_ended = is_paid(paid_off_month or last_month, card.pay_half, today)
        if changed("payment_method_id") or not is_ended:
            raise ApiError.invalid_field("payment_method_id", "archived")


async def _check_card_if_reopened(
    db: AsyncSession, plan: InstallmentPlan, *, final_month: date
) -> None:
    """A finished plan can sit on an archived card. If its last charge moves to `final_month` and
    that isn't paid yet, the archived card would charge again: 409 `payment_method_archived`."""
    card = await payment_methods.get_payment_method(db, plan.household_id, plan.payment_method_id)
    today = await households.today(db, plan.household_id)
    if not card.is_active and not is_paid(final_month, card.pay_half, today):
        raise ApiError(409, "payment_method_archived")


def _summarize(items: list[PlanWithProgress], this_month: date) -> PlansSummary:
    active = [item for item in items if not item.progress.is_ended]
    monthly_by_card: dict[uuid.UUID, Decimal] = {}
    for item in items:
        if charges_installment_in(item.plan, this_month):
            card_id = item.plan.payment_method_id
            so_far = monthly_by_card.get(card_id, ZERO)
            monthly_by_card[card_id] = so_far + item.plan.installment_amount
    # sum() starts at the int 0 unless told otherwise; ZERO keeps an empty total as "0.00".
    return PlansSummary(
        remaining_amount=sum((item.progress.remaining_amount for item in active), ZERO),
        monthly_amount=sum(monthly_by_card.values(), ZERO),
        active_count=len(active),
        monthly_by_card=monthly_by_card,
    )
