"""Recurring expenses ("gastos fijos" in the UI): `/api/recurring-expenses` (UI_DESIGN §4.8)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.db import get_session
from app.errors import ErrorResponse
from app.models import RecurringExpense
from app.schemas.common import AmountChangeCreate
from app.schemas.recurring_expenses import (
    RecurringExpenseCreate,
    RecurringExpenseList,
    RecurringExpenseRead,
    RecurringExpenseUpdate,
)
from app.services import categories, households, recurring_expenses

router = APIRouter(
    prefix="/recurring-expenses",
    tags=["recurring-expenses"],
    responses={401: {"model": ErrorResponse}},
)

Db = Annotated[AsyncSession, Depends(get_session)]
NOT_FOUND = {404: {"model": ErrorResponse}}
SUPERSEDED = {404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}}


async def _read_all(
    db: AsyncSession, user: CurrentUser, rows: list[RecurringExpense]
) -> list[RecurringExpenseRead]:
    this_month = await households.current_month(db, user.household_id)
    names = await categories.names_by_id(db, user.household_id)
    return [
        RecurringExpenseRead(
            id=row.id,
            name=row.name,
            amount=row.amount,
            responsible_user_id=row.responsible_user_id,
            category_id=row.category_id,
            category_name=names[row.category_id] if row.category_id else None,
            payment_method_id=row.payment_method_id,
            recurrence=row.recurrence,
            pay_half=row.pay_half,
            start_month=row.start_month,
            end_month=row.end_month,
            covers_category_id=row.covers_category_id,
            covers_category_name=names[row.covers_category_id] if row.covers_category_id else None,
            notes=row.notes,
            replaces_id=row.replaces_id,
            is_ended=row.end_month is not None and row.end_month < this_month,
        )
        for row in rows
    ]


async def _read(db: AsyncSession, user: CurrentUser, row: RecurringExpense) -> RecurringExpenseRead:
    [read] = await _read_all(db, user, [row])
    return read


@router.get("", response_model=RecurringExpenseList)
async def list_recurring_expenses(user: CurrentUser, db: Db) -> RecurringExpenseList:
    """Every recurring expense (its newest row), ended ones included (`is_ended`), by name."""
    rows = await recurring_expenses.list_recurring_expenses(db, user.household_id)
    return RecurringExpenseList(items=await _read_all(db, user, rows))


@router.post("", status_code=201, response_model=RecurringExpenseRead)
async def create_recurring_expense(
    body: RecurringExpenseCreate, user: CurrentUser, db: Db
) -> RecurringExpenseRead:
    created = await recurring_expenses.create_recurring_expense(
        db, user.household_id, user.id, body.model_dump()
    )
    return await _read(db, user, created)


@router.get("/{expense_id}", response_model=RecurringExpenseRead, responses=NOT_FOUND)
async def read_recurring_expense(
    expense_id: uuid.UUID, user: CurrentUser, db: Db
) -> RecurringExpenseRead:
    row = await recurring_expenses.get_recurring_expense(db, user.household_id, expense_id)
    return await _read(db, user, row)


@router.patch("/{expense_id}", response_model=RecurringExpenseRead, responses=SUPERSEDED)
async def update_recurring_expense(
    expense_id: uuid.UUID, body: RecurringExpenseUpdate, user: CurrentUser, db: Db
) -> RecurringExpenseRead:
    """Edit a recurring expense. `amount` here is a correction in place ("Corregir")."""
    updated = await recurring_expenses.update_recurring_expense(
        db, user.household_id, expense_id, body.model_dump(exclude_unset=True)
    )
    return await _read(db, user, updated)


@router.delete("/{expense_id}", status_code=204, responses=SUPERSEDED)
async def delete_recurring_expense(expense_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """For a recurring expense entered by mistake: deletes it with its history."""
    await recurring_expenses.delete_recurring_expense(db, user.household_id, expense_id)


@router.post(
    "/{expense_id}/amount-changes",
    status_code=201,
    response_model=RecurringExpenseRead,
    responses=SUPERSEDED,
)
async def change_recurring_expense_amount(
    expense_id: uuid.UUID, body: AmountChangeCreate, user: CurrentUser, db: Db
) -> RecurringExpenseRead:
    """The amount changes from `effective_month` on; the old amount stays in the history.
    Returns the new row (the recurring expense from now on)."""
    created = await recurring_expenses.change_amount(
        db, user.household_id, user.id, expense_id, body.amount, body.effective_month
    )
    return await _read(db, user, created)


@router.get("/{expense_id}/history", response_model=RecurringExpenseList, responses=NOT_FOUND)
async def recurring_expense_history(
    expense_id: uuid.UUID, user: CurrentUser, db: Db
) -> RecurringExpenseList:
    """Earlier amounts of this recurring expense, newest first."""
    rows = await recurring_expenses.history(db, user.household_id, expense_id)
    return RecurringExpenseList(items=await _read_all(db, user, rows))
