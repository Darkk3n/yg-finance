"""Installment plans ("compras a meses" in the UI): `/api/installment-plans` (UI_DESIGN §4.9)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.installment_plans import (
    CardMonthlyTotal,
    InstallmentPlanCreate,
    InstallmentPlanList,
    InstallmentPlanRead,
    InstallmentPlanSummary,
    InstallmentPlanUpdate,
    PayoffPut,
)
from app.services import categories, installment_plans
from app.services.installment_plans import PlanWithProgress

router = APIRouter(
    prefix="/installment-plans",
    tags=["installment-plans"],
    responses={401: {"model": ErrorResponse}},
)

Db = Annotated[AsyncSession, Depends(get_session)]
NOT_FOUND = {404: {"model": ErrorResponse}}
CONFLICT = {404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}}


async def _read_all(
    db: AsyncSession, user: CurrentUser, items: list[PlanWithProgress]
) -> list[InstallmentPlanRead]:
    names = await categories.names_by_id(db, user.household_id)
    return [
        InstallmentPlanRead(
            id=item.plan.id,
            name=item.plan.name,
            responsible_user_id=item.plan.responsible_user_id,
            payment_method_id=item.plan.payment_method_id,
            category_id=item.plan.category_id,
            category_name=names[item.plan.category_id] if item.plan.category_id else None,
            total_amount=item.plan.total_amount,
            installment_count=item.plan.installment_count,
            installment_amount=item.plan.installment_amount,
            first_charge_month=item.plan.first_charge_month,
            paid_off_month=item.plan.paid_off_month,
            payoff_amount=item.plan.payoff_amount_override if item.plan.paid_off_month else None,
            notes=item.plan.notes,
            created_at=item.plan.created_at,
            created_by_user_id=item.plan.created_by_user_id,
            last_month=item.progress.last_month,
            charges_done=item.progress.charges_done,
            remaining_count=item.progress.remaining_count,
            remaining_amount=item.progress.remaining_amount,
            next_charge_month=item.progress.next_charge_month,
            is_ended=item.progress.is_ended,
        )
        for item in items
    ]


async def _read(db: AsyncSession, user: CurrentUser, item: PlanWithProgress) -> InstallmentPlanRead:
    [read] = await _read_all(db, user, [item])
    return read


@router.get("", response_model=InstallmentPlanList)
async def list_installment_plans(user: CurrentUser, db: Db) -> InstallmentPlanList:
    """Every plan, finished and paid-off ones included (`is_ended`), by card then name, with the
    totals of the ones still running."""
    items, summary = await installment_plans.list_plans(db, user.household_id)
    return InstallmentPlanList(
        items=await _read_all(db, user, items),
        summary=InstallmentPlanSummary(
            remaining_amount=summary.remaining_amount,
            monthly_amount=summary.monthly_amount,
            active_count=summary.active_count,
            monthly_by_card=[
                CardMonthlyTotal(payment_method_id=card_id, monthly_amount=amount)
                for card_id, amount in summary.monthly_by_card.items()
            ],
        ),
    )


@router.post("", status_code=201, response_model=InstallmentPlanRead)
async def create_installment_plan(
    body: InstallmentPlanCreate, user: CurrentUser, db: Db
) -> InstallmentPlanRead:
    created = await installment_plans.create_plan(db, user.household_id, user.id, body.model_dump())
    return await _read(db, user, created)


@router.get("/{plan_id}", response_model=InstallmentPlanRead, responses=NOT_FOUND)
async def read_installment_plan(
    plan_id: uuid.UUID, user: CurrentUser, db: Db
) -> InstallmentPlanRead:
    return await _read(db, user, await installment_plans.get_plan(db, user.household_id, plan_id))


@router.patch("/{plan_id}", response_model=InstallmentPlanRead, responses=NOT_FOUND)
async def update_installment_plan(
    plan_id: uuid.UUID, body: InstallmentPlanUpdate, user: CurrentUser, db: Db
) -> InstallmentPlanRead:
    updated = await installment_plans.update_plan(
        db, user.household_id, plan_id, body.model_dump(exclude_unset=True)
    )
    return await _read(db, user, updated)


@router.delete("/{plan_id}", status_code=204, responses=NOT_FOUND)
async def delete_installment_plan(plan_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """Deletes the plan, paid off or not, from past quincenas too."""
    await installment_plans.delete_plan(db, user.household_id, plan_id)


@router.put("/{plan_id}/payoff", response_model=InstallmentPlanRead, responses=CONFLICT)
async def pay_off_installment_plan(
    plan_id: uuid.UUID, body: PayoffPut, user: CurrentUser, db: Db
) -> InstallmentPlanRead:
    """ "Liquidar": pays the rest of the plan in `month`. Returns the plan."""
    updated = await installment_plans.pay_off(
        db, user.household_id, plan_id, body.month, body.amount
    )
    return await _read(db, user, updated)


@router.delete("/{plan_id}/payoff", status_code=204, responses=CONFLICT)
async def undo_installment_plan_payoff(plan_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """ "Deshacer liquidación": the installments continue as before."""
    await installment_plans.undo_payoff(db, user.household_id, plan_id)
