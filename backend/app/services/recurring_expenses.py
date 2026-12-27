"""Recurring expenses ("gastos fijos"): list, create, edit, change the amount, history and delete
(DATA_MODEL §5 and §5.0, UI_DESIGN §4.8). Amount changes, history and the recurrence rules are
shared with incomes: `app/services/recurrence_chains.py`. This module adds the card and
set-aside fund rules.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import Category, PaymentMethod, RecurrenceKind, RecurringExpense
from app.services import households, recurrence_chains


async def list_recurring_expenses(
    db: AsyncSession, household_id: uuid.UUID
) -> list[RecurringExpense]:
    """The newest row of every recurring expense, ended ones included, by name."""
    return await recurrence_chains.list_newest(db, RecurringExpense, household_id)


async def get_recurring_expense(
    db: AsyncSession, household_id: uuid.UUID, expense_id: uuid.UUID
) -> RecurringExpense:
    return await recurrence_chains.get_row(db, RecurringExpense, household_id, expense_id)


async def create_recurring_expense(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, fields: dict[str, Any]
) -> RecurringExpense:
    values = await _check_references(db, household_id, fields, current=None)
    expense = RecurringExpense(household_id=household_id, created_by_user_id=user_id, **values)
    recurrence_chains.apply_recurrence_rules(expense)
    db.add(expense)
    await db.commit()
    return expense


async def update_recurring_expense(
    db: AsyncSession, household_id: uuid.UUID, expense_id: uuid.UUID, changes: dict[str, Any]
) -> RecurringExpense:
    """Apply a PATCH (only the fields sent). Only the newest row of an item can be edited."""
    expense = await recurrence_chains.get_newest_for_update(
        db, RecurringExpense, household_id, expense_id
    )
    # Every query runs before the first setattr: a query makes SQLAlchemy send pending changes
    # first ("autoflush"), and a half-edited row would break a CHECK constraint.
    values = await _check_references(db, household_id, changes, current=expense)
    for field, value in values.items():
        setattr(expense, field, value)
    recurrence_chains.apply_recurrence_rules(expense)
    await db.commit()
    return expense


async def change_amount(
    db: AsyncSession,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    expense_id: uuid.UUID,
    amount: Decimal,
    effective_month: date,
) -> RecurringExpense:
    return await recurrence_chains.change_amount(
        db, RecurringExpense, household_id, user_id, expense_id, amount, effective_month
    )


async def history(
    db: AsyncSession, household_id: uuid.UUID, expense_id: uuid.UUID
) -> list[RecurringExpense]:
    return await recurrence_chains.history(db, RecurringExpense, household_id, expense_id)


async def delete_recurring_expense(
    db: AsyncSession, household_id: uuid.UUID, expense_id: uuid.UUID
) -> None:
    await recurrence_chains.delete_with_history(db, RecurringExpense, household_id, expense_id)


async def _check_references(
    db: AsyncSession,
    household_id: uuid.UUID,
    sent: dict[str, Any],
    *,
    current: RecurringExpense | None,
) -> dict[str, Any]:
    """Check the person, categories and card of a create (`current=None`) or an edit, and return
    the values to save: the ones sent, plus those the card decides.

    An unchanged reference isn't checked again once the item has ended, so an old item keeps a
    deleted category or an archived card and can still be renamed. An item that is active (or
    becomes so again) needs its card and the category it covers to be usable.
    """

    # Functions inside a function see its variables ≈ C# local functions.
    def result(field: str) -> Any:
        """The field's value after this change."""
        if field in sent or current is None:
            return sent.get(field)
        return getattr(current, field)

    def changed(field: str) -> bool:
        return field in sent and (current is None or sent[field] != getattr(current, field))

    values = dict(sent)  # a copy, so the caller's dict isn't modified
    card_id = result("payment_method_id")

    if card_id is not None:
        if result("recurrence") is RecurrenceKind.EVERY_PAY_PERIOD:
            raise ApiError.invalid_field("recurrence", "not_allowed_with_card")
        if sent.get("covers_category_id") is not None:
            raise ApiError.invalid_field("covers_category_id", "not_allowed_with_card")
        # Moving a fund to a card turns the fund off (UI_DESIGN §4.8).
        values["covers_category_id"] = None

    one_time = result("recurrence") is RecurrenceKind.ONE_TIME
    last_month = result("start_month") if one_time else result("end_month")
    this_month = await households.current_month(db, household_id)
    is_ended = last_month is not None and last_month < this_month

    responsible_id = result("responsible_user_id")
    if responsible_id is not None and changed("responsible_user_id"):
        await households.check_member(db, household_id, responsible_id, field="responsible_user_id")

    category_id = result("category_id")
    if category_id is not None and changed("category_id"):
        await _check_category(db, household_id, category_id, field="category_id")

    covered_id = result("covers_category_id") if card_id is None else None
    if covered_id is not None and (changed("covers_category_id") or not is_ended):
        await _check_category(db, household_id, covered_id, field="covers_category_id")

    if card_id is not None:
        card = await _find_card(db, household_id, card_id)
        if not card.is_active and (changed("payment_method_id") or not is_ended):
            raise ApiError.invalid_field("payment_method_id", "archived")
        if changed("payment_method_id"):
            values["pay_half"] = card.pay_half
        else:
            # Copied when the card was chosen; a value sent by the client is ignored.
            values.pop("pay_half", None)

    return values


async def _check_category(
    db: AsyncSession, household_id: uuid.UUID, category_id: uuid.UUID, *, field: str
) -> None:
    found = await db.scalar(
        select(Category.id).where(
            Category.id == category_id,
            Category.household_id == household_id,
            Category.deleted_at.is_(None),
        )
    )
    if found is None:
        raise ApiError.invalid_field(field, "not_in_household")


async def _find_card(
    db: AsyncSession, household_id: uuid.UUID, card_id: uuid.UUID
) -> PaymentMethod:
    # Not payment_methods.get_payment_method: a wrong id in the body is a 422 on that field,
    # while a 404 is for a wrong id in the URL.
    card = await db.scalar(
        select(PaymentMethod).where(
            PaymentMethod.id == card_id,
            PaymentMethod.household_id == household_id,
            PaymentMethod.deleted_at.is_(None),
        )
    )
    if card is None:
        raise ApiError.invalid_field("payment_method_id", "not_in_household")
    return card
