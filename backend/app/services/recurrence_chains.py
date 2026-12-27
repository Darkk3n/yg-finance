"""What incomes and recurring expenses share: recurrence rules, amount changes and history
(DATA_MODEL §5, UI_DESIGN §4.7).

An item can be a chain of rows: an amount change ends the current row the month before and adds
a new row pointing back to it with `replaces_id`. The newest row of a chain is the item; the
older ones are its history. Every query filters by the caller's household (404 otherwise).

`[Row: (Income, RecurringExpense)]` makes a function generic: `Row` is one of those two models,
the same one everywhere in a call ≈ `Task<TRow> GetRow<TRow>(...)` in C#. C# can only constrain
to a common base type or interface; Python can list the allowed types.
"""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import exists, func, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.errors import ApiError
from app.models import Income, RecurrenceKind, RecurringExpense
from app.periods import add_months

# The 409 for a row already replaced by an amount change. Classes are objects, so they can be
# dictionary keys ≈ Dictionary<Type, string>.
_SUPERSEDED_CODES = {
    Income: "income_superseded",
    RecurringExpense: "recurring_expense_superseded",
}

# Columns an amount change doesn't copy to the new row: new values, or filled in by the database.
_NOT_COPIED = {
    "id",
    "created_at",
    "updated_at",
    "created_by_user_id",
    "deleted_at",
    "amount",
    "start_month",
    "replaces_id",
}


async def list_newest[Row: (Income, RecurringExpense)](
    db: AsyncSession, model: type[Row], household_id: uuid.UUID
) -> list[Row]:
    """The newest row of every item (rows replaced by an amount change are left out: they are
    the history), ended ones included, by name."""
    # `aliased` = the same table under a second name, to compare a row with other rows of the
    # same table (≈ joining a table to itself with two aliases in SQL).
    newer = aliased(model)
    replaced = exists().where(
        newer.replaces_id == model.id,
        newer.household_id == household_id,
        newer.deleted_at.is_(None),
    )
    result = await db.scalars(
        select(model)
        .where(model.household_id == household_id, model.deleted_at.is_(None), ~replaced)
        .order_by(func.lower(model.name), model.start_month)
    )
    return list(result)


async def get_row[Row: (Income, RecurringExpense)](
    db: AsyncSession, model: type[Row], household_id: uuid.UUID, row_id: uuid.UUID
) -> Row:
    """One row, newest or history, or 404."""
    return await _get(db, model, household_id, row_id, lock=False)


async def get_newest_for_update[Row: (Income, RecurringExpense)](
    db: AsyncSession, model: type[Row], household_id: uuid.UUID, row_id: uuid.UUID
) -> Row:
    """The row to change, or 404. Rows replaced by an amount change are read-only: 409.

    The row stays locked (`SELECT … FOR UPDATE`) until the commit, so two people changing the
    same item at once take turns instead of forking its history.
    """
    row = await _get(db, model, household_id, row_id, lock=True)
    newer = await db.scalar(
        select(model.id).where(
            model.replaces_id == row.id,
            model.household_id == household_id,
            model.deleted_at.is_(None),
        )
    )
    if newer is not None:
        raise ApiError(409, _SUPERSEDED_CODES[model])
    return row


async def change_amount[Row: (Income, RecurringExpense)](
    db: AsyncSession,
    model: type[Row],
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    row_id: uuid.UUID,
    amount: Decimal,
    effective_month: date,
) -> Row:
    """ "Cambiar desde <mes>": end this row the month before `effective_month` and add a row with
    the new amount from then on, everything else the same. Returns the new row.

    `effective_month` must be after the row's first month (otherwise it's a correction, a PATCH)
    and not after its last one; a one-time item has a single month, so it can't change.
    """
    row = await get_newest_for_update(db, model, household_id, row_id)
    after_start = effective_month > row.start_month
    before_end = row.end_month is None or effective_month <= row.end_month
    if not (after_start and before_end):
        raise ApiError.invalid_field("effective_month", "out_of_range")

    # `inspect(model).column_attrs` lists the model's columns (≈ EF Core's
    # `context.Model.FindEntityType(...).GetProperties()`), so a column added later is copied too.
    copied = {
        column.key: getattr(row, column.key)
        for column in inspect(model).column_attrs
        if column.key not in _NOT_COPIED
    }
    new = model(
        **copied,
        amount=amount,
        start_month=effective_month,
        replaces_id=row.id,
        created_by_user_id=user_id,
    )
    row.end_month = add_months(effective_month, -1)
    db.add(new)
    await db.commit()
    return new


async def history[Row: (Income, RecurringExpense)](
    db: AsyncSession, model: type[Row], household_id: uuid.UUID, row_id: uuid.UUID
) -> list[Row]:
    """The rows this one replaced, newest first (the edit form's Historial)."""
    return await _earlier_rows(db, model, await get_row(db, model, household_id, row_id))


async def delete_with_history[Row: (Income, RecurringExpense)](
    db: AsyncSession, model: type[Row], household_id: uuid.UUID, row_id: uuid.UUID
) -> None:
    """Soft delete an item entered by mistake, with its whole history: it also disappears from
    past quincenas (UI_DESIGN §4.7). To stop an item, set `end_month` instead."""
    row = await get_newest_for_update(db, model, household_id, row_id)
    now = datetime.now(UTC)
    for each in [row, *await _earlier_rows(db, model, row)]:
        each.deleted_at = now
    await db.commit()


def apply_recurrence_rules(row: Income | RecurringExpense) -> None:
    """Make the row follow DATA_MODEL §5 before saving (the CHECK constraints are the backstop).

    Every-quincena items happen in both halves, so a `pay_half` sent along is dropped; monthly
    and one-time ones need it. A one-time item is a single month, so its end is its start.
    """
    if row.recurrence is RecurrenceKind.EVERY_PAY_PERIOD:
        row.pay_half = None
    elif row.pay_half is None:
        raise ApiError.invalid_field("pay_half", "missing")

    if row.recurrence is RecurrenceKind.ONE_TIME:
        row.end_month = row.start_month
    elif row.end_month is not None and row.end_month < row.start_month:
        raise ApiError.invalid_field("end_month", "end_before_start")


async def _get[Row: (Income, RecurringExpense)](
    db: AsyncSession, model: type[Row], household_id: uuid.UUID, row_id: uuid.UUID, *, lock: bool
) -> Row:
    query = select(model).where(
        model.id == row_id, model.household_id == household_id, model.deleted_at.is_(None)
    )
    row = await db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise ApiError(404, "not_found")
    return row


async def _earlier_rows[Row: (Income, RecurringExpense)](
    db: AsyncSession, model: type[Row], row: Row
) -> list[Row]:
    # Follow `replaces_id` back one row at a time. A chain grows by one row per amount change,
    # so it stays short; a recursive SQL query would be one round trip but harder to read.
    rows: list[Row] = []
    previous_id = row.replaces_id
    while previous_id is not None:
        previous = await db.scalar(
            select(model).where(
                model.id == previous_id,
                model.household_id == row.household_id,
                model.deleted_at.is_(None),
            )
        )
        if previous is None:
            break
        rows.append(previous)
        previous_id = previous.replaces_id
    return rows
