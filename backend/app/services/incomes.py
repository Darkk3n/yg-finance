"""Incomes ("ingresos"): list, create, edit, change the amount, history and delete
(DATA_MODEL §5, UI_DESIGN §4.7). Amount changes, history and the recurrence rules are shared with
recurring expenses: `app/services/recurrence_chains.py`.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Income
from app.services import households, recurrence_chains


async def list_incomes(db: AsyncSession, household_id: uuid.UUID) -> list[Income]:
    """The newest row of every income, ended ones included, by name."""
    return await recurrence_chains.list_newest(db, Income, household_id)


async def get_income(db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID) -> Income:
    return await recurrence_chains.get_row(db, Income, household_id, income_id)


async def create_income(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, fields: dict[str, Any]
) -> Income:
    await households.check_member(db, household_id, fields["user_id"], field="user_id")
    income = Income(household_id=household_id, created_by_user_id=user_id, **fields)
    recurrence_chains.apply_recurrence_rules(income)
    db.add(income)
    await db.commit()
    return income


async def update_income(
    db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID, changes: dict[str, Any]
) -> Income:
    """Apply a PATCH (only the fields sent). Only the newest row of an income can be edited."""
    income = await recurrence_chains.get_newest_for_update(db, Income, household_id, income_id)
    if "user_id" in changes:
        await households.check_member(db, household_id, changes["user_id"], field="user_id")
    for field, value in changes.items():
        setattr(income, field, value)
    recurrence_chains.apply_recurrence_rules(income)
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
    return await recurrence_chains.change_amount(
        db, Income, household_id, user_id, income_id, amount, effective_month
    )


async def history(db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID) -> list[Income]:
    return await recurrence_chains.history(db, Income, household_id, income_id)


async def delete_income(db: AsyncSession, household_id: uuid.UUID, income_id: uuid.UUID) -> None:
    await recurrence_chains.delete_with_history(db, Income, household_id, income_id)
