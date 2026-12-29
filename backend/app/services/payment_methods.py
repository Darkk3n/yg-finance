"""Cards ("tarjetas"): list, create, edit, archive and delete (DATA_MODEL §5, UI_DESIGN §4.10).

Every function takes the caller's household id from the session and filters by it, so another
household's card answers 404, exactly like one that doesn't exist (API.md §7). Each function that
changes data is one complete change and commits.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.installments import plan_progress
from app.models import InstallmentPlan, PaymentMethod, RecurrenceKind, RecurringExpense
from app.services import households
from app.services.unique_names import commit_checking_name

# The partial unique index on (household_id, lower(name)) of app/models/payment_methods.py.
_NAME_INDEX = "uq_payment_methods_household_id_name"

# How an item reads in the "No se puede archivar" dialog (API.md §7 `details.items`). A card
# never has `every_pay_period` items.
_RECURRENCE_LABELS = {RecurrenceKind.MONTHLY: "mensual", RecurrenceKind.ONE_TIME: "una vez"}


async def list_payment_methods(db: AsyncSession, household_id: uuid.UUID) -> list[PaymentMethod]:
    """All cards not deleted, archived ones included, ordered by quincena then name."""
    result = await db.scalars(
        select(PaymentMethod)
        .where(PaymentMethod.household_id == household_id, PaymentMethod.deleted_at.is_(None))
        .order_by(PaymentMethod.pay_half, func.lower(PaymentMethod.name))
    )
    return list(result)


async def get_payment_method(
    db: AsyncSession, household_id: uuid.UUID, payment_method_id: uuid.UUID
) -> PaymentMethod:
    payment_method = await db.scalar(
        select(PaymentMethod).where(
            PaymentMethod.id == payment_method_id,
            PaymentMethod.household_id == household_id,
            PaymentMethod.deleted_at.is_(None),
        )
    )
    if payment_method is None:
        raise ApiError(404, "not_found")
    return payment_method


async def find_card(db: AsyncSession, household_id: uuid.UUID, card_id: uuid.UUID) -> PaymentMethod:
    """The card a planning item sends as `payment_method_id`. Unlike `get_payment_method`, a wrong
    id is a 422 on that field: 404 is for a wrong id in the URL."""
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


async def create_payment_method(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, fields: dict[str, Any]
) -> PaymentMethod:
    # `**fields` unpacks the dict into keyword arguments: PaymentMethod(name=..., kind=..., ...).
    # The schema (PaymentMethodCreate) decides which keys can be there.
    payment_method = PaymentMethod(household_id=household_id, created_by_user_id=user_id, **fields)
    db.add(payment_method)
    await _commit(db)
    return payment_method


async def update_payment_method(
    db: AsyncSession,
    household_id: uuid.UUID,
    payment_method_id: uuid.UUID,
    changes: dict[str, Any],
) -> PaymentMethod:
    """Apply a PATCH: `changes` holds only the fields the client sent.

    Archiving (`is_active` from true to false) is refused while the card still charges
    something: 409 `payment_method_in_use`, with the items in `details` for the UI's dialog.
    Changing the cut-off day or quincena does not touch stored expenses (UI_DESIGN §4.10).
    """
    payment_method = await get_payment_method(db, household_id, payment_method_id)
    # `.get(key)` returns None when the key is missing, instead of raising KeyError like `[key]`
    # (TryGetValue without the out parameter).
    if changes.get("is_active") is False and payment_method.is_active:
        charges = await active_charges(db, payment_method)
        if charges:
            raise ApiError(409, "payment_method_in_use", details={"items": charges})
    for field, value in changes.items():
        setattr(payment_method, field, value)
    await _commit(db)
    return payment_method


async def delete_payment_method(
    db: AsyncSession, household_id: uuid.UUID, payment_method_id: uuid.UUID
) -> None:
    """Soft delete a card added by mistake: only while nothing was ever recorded on it
    (else 409 `payment_method_has_history`; archive it instead). Its name becomes free again."""
    payment_method = await get_payment_method(db, household_id, payment_method_id)
    if await has_history(db, payment_method):
        raise ApiError(409, "payment_method_has_history")
    payment_method.deleted_at = datetime.now(UTC)
    await db.commit()


async def active_charges(db: AsyncSession, payment_method: PaymentMethod) -> list[str]:
    """What the card still charges: active or future recurring expenses and installment plans,
    as labels for the "No se puede archivar" dialog ("Seguro (mensual)", "Refrigerador (4 de 12)").
    """
    today = await households.today(db, payment_method.household_id)
    this_month = today.replace(day=1)
    expenses = await db.scalars(
        select(RecurringExpense)
        .where(
            RecurringExpense.household_id == payment_method.household_id,
            RecurringExpense.payment_method_id == payment_method.id,
            RecurringExpense.deleted_at.is_(None),
            or_(RecurringExpense.end_month.is_(None), RecurringExpense.end_month >= this_month),
        )
        .order_by(func.lower(RecurringExpense.name), RecurringExpense.start_month)
    )
    labels = [f"{expense.name} ({_RECURRENCE_LABELS[expense.recurrence]})" for expense in expenses]
    # An amount change set for a future month leaves two rows of the same item: list it once.
    labels = list(dict.fromkeys(labels))

    plans = await db.scalars(
        select(InstallmentPlan)
        .where(
            InstallmentPlan.household_id == payment_method.household_id,
            InstallmentPlan.payment_method_id == payment_method.id,
            InstallmentPlan.deleted_at.is_(None),
        )
        .order_by(func.lower(InstallmentPlan.name), InstallmentPlan.first_charge_month)
    )
    for plan in plans:
        progress = plan_progress(plan, payment_method.pay_half, today)
        if not progress.is_ended:
            labels.append(f"{plan.name} ({progress.charges_done} de {plan.installment_count})")
    return labels


async def has_history(db: AsyncSession, payment_method: PaymentMethod) -> bool:
    """Whether any recurring expense, installment plan or expense was ever recorded on the card
    (ended ones count; deleted ones, entered by mistake, don't).

    Expenses are added in step 5.
    """
    # Classes are values, so one query can be written for both tables.
    for model in (RecurringExpense, InstallmentPlan):
        found = await db.scalar(
            select(model.id)
            .where(
                model.household_id == payment_method.household_id,
                model.payment_method_id == payment_method.id,
                model.deleted_at.is_(None),
            )
            .limit(1)
        )
        if found is not None:
            return True
    return False


async def _commit(db: AsyncSession) -> None:
    await commit_checking_name(db, index=_NAME_INDEX, code="payment_method_name_taken")
