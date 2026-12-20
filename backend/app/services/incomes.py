"""Incomes ("ingresos"): list, create, edit, change the amount, history and delete
(DATA_MODEL §5, UI_DESIGN §4.7).

An income can be a chain of rows: an amount change ends the current row the month before and adds
a new row pointing back to it with `replaces_id`. The newest row of a chain is the income; the
older ones are its history. Every function filters by the caller's household (404 otherwise).
"""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.errors import ApiError
from app.models import Income, RecurrenceKind, User
from app.periods import add_months


async def list_incomes(db: AsyncSession, household_id: uuid.UUID) -> list[Income]:
    """The newest row of every income (rows replaced by an amount change are left out: they are
    the history), ended ones included, by name."""
    # `aliased` = the same table under a second name, to compare a row with other rows of the
    # same table (≈ joining a table to itself with two aliases in SQL).
    newer = aliased(Income)
    replaced = exists().where(newer.replaces_id == Income.id, newer.deleted_at.is_(None))
    result = await db.scalars(
        select(Income)
        .where(Income.household_id == household_id, Income.deleted_at.is_(None), ~replaced)
        .order_by(func.lower(Income.name), Income.start_month)
    )
    return list(result)


async def get_income(
    db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID, *, lock: bool = False
) -> Income:
    """One row, or 404. `lock=True` holds the row (`SELECT … FOR UPDATE`) until the commit, so
    two people changing the same income at once take turns instead of forking its history."""
    query = select(Income).where(
        Income.id == income_id,
        Income.household_id == household_id,
        Income.deleted_at.is_(None),
    )
    income = await db.scalar(query.with_for_update() if lock else query)
    if income is None:
        raise ApiError(404, "not_found")
    return income


async def create_income(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, fields: dict[str, Any]
) -> Income:
    await _check_member(db, household_id, fields["user_id"])
    income = Income(household_id=household_id, created_by_user_id=user_id, **fields)
    _apply_recurrence_rules(income)
    db.add(income)
    await db.commit()
    return income


async def update_income(
    db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID, changes: dict[str, Any]
) -> Income:
    """Apply a PATCH (only the fields sent). Only the newest row of an income can be edited."""
    income = await get_income(db, household_id, income_id, lock=True)
    await _check_latest(db, income)
    if "user_id" in changes:
        await _check_member(db, household_id, changes["user_id"])
    for field, value in changes.items():
        setattr(income, field, value)
    _apply_recurrence_rules(income)
    await db.commit()
    return income


async def change_amount(
    db: AsyncSession,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    income_id: uuid.UUID,
    amount: Decimal,
    effective_month: date,
) -> Income:
    """ "Cambiar desde <mes>": end this row the month before `effective_month` and add a row with
    the new amount from then on, with the same end. Returns the new row.

    `effective_month` must be after the row's first month (otherwise it's a correction, a PATCH)
    and not after its last one; a one-time income has a single month, so it can't change.
    """
    income = await get_income(db, household_id, income_id, lock=True)
    await _check_latest(db, income)
    after_start = effective_month > income.start_month
    before_end = income.end_month is None or effective_month <= income.end_month
    if not (after_start and before_end):
        raise ApiError.invalid_field("effective_month", "out_of_range")

    new = Income(
        household_id=household_id,
        created_by_user_id=user_id,
        user_id=income.user_id,
        name=income.name,
        amount=amount,
        recurrence=income.recurrence,
        pay_half=income.pay_half,
        start_month=effective_month,
        end_month=income.end_month,
        notes=income.notes,
        replaces_id=income.id,
    )
    income.end_month = add_months(effective_month, -1)
    db.add(new)
    await db.commit()
    return new


async def history(db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID) -> list[Income]:
    """The rows this one replaced, newest first (the edit form's Historial)."""
    income = await get_income(db, household_id, income_id)
    return await _earlier_rows(db, income)


async def delete_income(db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID) -> None:
    """Soft delete an income entered by mistake, with its whole history: it also disappears from
    past quincenas (UI_DESIGN §4.7). To stop an income, set `end_month` instead."""
    income = await get_income(db, household_id, income_id, lock=True)
    await _check_latest(db, income)
    now = datetime.now(UTC)
    for row in [income, *await _earlier_rows(db, income)]:
        row.deleted_at = now
    await db.commit()


def _apply_recurrence_rules(income: Income) -> None:
    """Make the row follow DATA_MODEL §5 before saving (the CHECK constraints are the backstop).

    Every-quincena items happen in both halves, so a `pay_half` sent along is dropped; monthly
    and one-time ones need it. A one-time item is a single month, so its end is its start.
    """
    if income.recurrence is RecurrenceKind.EVERY_PAY_PERIOD:
        income.pay_half = None
    elif income.pay_half is None:
        raise ApiError.invalid_field("pay_half", "missing")

    if income.recurrence is RecurrenceKind.ONE_TIME:
        income.end_month = income.start_month
    elif income.end_month is not None and income.end_month < income.start_month:
        raise ApiError.invalid_field("end_month", "end_before_start")


async def _check_member(db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID) -> None:
    """`user_id` in the body must be someone in the caller's household."""
    member = await db.scalar(
        select(User.id).where(User.id == user_id, User.household_id == household_id)
    )
    if member is None:
        raise ApiError.invalid_field("user_id", "not_in_household")


async def _check_latest(db: AsyncSession, income: Income) -> None:
    """Rows replaced by an amount change are history: read-only (409 `income_superseded`)."""
    newer = await db.scalar(
        select(Income.id).where(Income.replaces_id == income.id, Income.deleted_at.is_(None))
    )
    if newer is not None:
        raise ApiError(409, "income_superseded")


async def _earlier_rows(db: AsyncSession, income: Income) -> list[Income]:
    # Follow `replaces_id` back one row at a time. A chain grows by one row per amount change,
    # so it stays short; a recursive SQL query would be one round trip but harder to read.
    rows: list[Income] = []
    previous_id = income.replaces_id
    while previous_id is not None:
        previous = await db.scalar(
            select(Income).where(Income.id == previous_id, Income.deleted_at.is_(None))
        )
        if previous is None:
            break
        rows.append(previous)
        previous_id = previous.replaces_id
    return rows
