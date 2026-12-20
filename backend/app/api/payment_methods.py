"""Cards ("tarjetas" in the UI): `/api/payment-methods` (UI_DESIGN §4.10)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.db import get_session
from app.errors import ErrorResponse
from app.models import PaymentMethod
from app.schemas.payment_methods import (
    PaymentMethodCreate,
    PaymentMethodList,
    PaymentMethodRead,
    PaymentMethodUpdate,
)
from app.services import payment_methods

router = APIRouter(
    prefix="/payment-methods",
    tags=["payment-methods"],
    responses={401: {"model": ErrorResponse}},
)

Db = Annotated[AsyncSession, Depends(get_session)]


async def _read(db: AsyncSession, payment_method: PaymentMethod) -> PaymentMethodRead:
    # Built field by field (not model_validate(..., from_attributes=True)) because `can_delete`
    # is computed, not a column. Pydantic checks `pay_half` is 1 or 2 here too.
    return PaymentMethodRead(
        id=payment_method.id,
        name=payment_method.name,
        kind=payment_method.kind,
        pay_half=payment_method.pay_half,
        statement_cut_day=payment_method.statement_cut_day,
        due_day=payment_method.due_day,
        is_active=payment_method.is_active,
        can_delete=not await payment_methods.has_history(db, payment_method),
    )


@router.get("", response_model=PaymentMethodList)
async def list_payment_methods(user: CurrentUser, db: Db) -> PaymentMethodList:
    """Every card, archived ones included (`is_active: false`), by quincena then name."""
    rows = await payment_methods.list_payment_methods(db, user.household_id)
    return PaymentMethodList(items=[await _read(db, row) for row in rows])


@router.post(
    "",
    status_code=201,
    response_model=PaymentMethodRead,
    responses={409: {"model": ErrorResponse}},
)
async def create_payment_method(
    body: PaymentMethodCreate, user: CurrentUser, db: Db
) -> PaymentMethodRead:
    created = await payment_methods.create_payment_method(
        db, user.household_id, user.id, body.model_dump()
    )
    return await _read(db, created)


@router.get(
    "/{payment_method_id}",
    response_model=PaymentMethodRead,
    responses={404: {"model": ErrorResponse}},
)
async def read_payment_method(
    payment_method_id: uuid.UUID, user: CurrentUser, db: Db
) -> PaymentMethodRead:
    row = await payment_methods.get_payment_method(db, user.household_id, payment_method_id)
    return await _read(db, row)


@router.patch(
    "/{payment_method_id}",
    response_model=PaymentMethodRead,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def update_payment_method(
    payment_method_id: uuid.UUID, body: PaymentMethodUpdate, user: CurrentUser, db: Db
) -> PaymentMethodRead:
    """Edit, archive (`is_active: false`) or reactivate (`is_active: true`) a card."""
    updated = await payment_methods.update_payment_method(
        db, user.household_id, payment_method_id, body.model_dump(exclude_unset=True)
    )
    return await _read(db, updated)


@router.delete(
    "/{payment_method_id}",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def delete_payment_method(payment_method_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """Only for a card added by mistake; one with history is archived instead (409)."""
    await payment_methods.delete_payment_method(db, user.household_id, payment_method_id)
