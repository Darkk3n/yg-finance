"""Incomes ("ingresos" in the UI): `/api/incomes` (UI_DESIGN §4.7)."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.db import get_session
from app.errors import ErrorResponse
from app.models import Income
from app.schemas.common import AmountChangeCreate
from app.schemas.incomes import IncomeCreate, IncomeList, IncomeRead, IncomeUpdate
from app.services import households, incomes

router = APIRouter(prefix="/incomes", tags=["incomes"], responses={401: {"model": ErrorResponse}})

Db = Annotated[AsyncSession, Depends(get_session)]
NOT_FOUND = {404: {"model": ErrorResponse}}
SUPERSEDED = {404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}}


def _read(income: Income, this_month: date) -> IncomeRead:
    return IncomeRead(
        id=income.id,
        user_id=income.user_id,
        name=income.name,
        amount=income.amount,
        recurrence=income.recurrence,
        pay_half=income.pay_half,
        start_month=income.start_month,
        end_month=income.end_month,
        notes=income.notes,
        replaces_id=income.replaces_id,
        is_ended=income.end_month is not None and income.end_month < this_month,
    )


async def _this_month(db: AsyncSession, user: CurrentUser) -> date:
    return await households.current_month(db, user.household_id)


@router.get("", response_model=IncomeList)
async def list_incomes(user: CurrentUser, db: Db) -> IncomeList:
    """Every income (its newest row), ended ones included (`is_ended`), by name."""
    rows = await incomes.list_incomes(db, user.household_id)
    this_month = await _this_month(db, user)
    return IncomeList(items=[_read(row, this_month) for row in rows])


@router.post("", status_code=201, response_model=IncomeRead)
async def create_income(body: IncomeCreate, user: CurrentUser, db: Db) -> IncomeRead:
    created = await incomes.create_income(db, user.household_id, user.id, body.model_dump())
    return _read(created, await _this_month(db, user))


@router.get("/{income_id}", response_model=IncomeRead, responses=NOT_FOUND)
async def read_income(income_id: uuid.UUID, user: CurrentUser, db: Db) -> IncomeRead:
    row = await incomes.get_income(db, user.household_id, income_id)
    return _read(row, await _this_month(db, user))


@router.patch("/{income_id}", response_model=IncomeRead, responses=SUPERSEDED)
async def update_income(
    income_id: uuid.UUID, body: IncomeUpdate, user: CurrentUser, db: Db
) -> IncomeRead:
    """Edit an income. `amount` here is a correction in place ("Corregir")."""
    updated = await incomes.update_income(
        db, user.household_id, income_id, body.model_dump(exclude_unset=True)
    )
    return _read(updated, await _this_month(db, user))


@router.delete("/{income_id}", status_code=204, responses=SUPERSEDED)
async def delete_income(income_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """For an income entered by mistake: deletes it with its history."""
    await incomes.delete_income(db, user.household_id, income_id)


@router.post(
    "/{income_id}/amount-changes", status_code=201, response_model=IncomeRead, responses=SUPERSEDED
)
async def change_amount(
    income_id: uuid.UUID, body: AmountChangeCreate, user: CurrentUser, db: Db
) -> IncomeRead:
    """The amount changes from `effective_month` on; the old amount stays in the history.
    Returns the new row (the income from now on)."""
    created = await incomes.change_amount(
        db, user.household_id, user.id, income_id, body.amount, body.effective_month
    )
    return _read(created, await _this_month(db, user))


@router.get("/{income_id}/history", response_model=IncomeList, responses=NOT_FOUND)
async def income_history(income_id: uuid.UUID, user: CurrentUser, db: Db) -> IncomeList:
    """Earlier amounts of this income, newest first."""
    rows = await incomes.history(db, user.household_id, income_id)
    this_month = await _this_month(db, user)
    return IncomeList(items=[_read(row, this_month) for row in rows])
