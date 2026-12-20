"""Request and response bodies for cards (`/api/payment-methods`; "tarjetas" in the UI)."""

import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.models import PaymentMethodKind
from app.schemas.common import Name, RequestModel, UpdateModel

# `Literal[1, 2]` accepts only those two values, and OpenAPI shows them as an enum, so the
# generated TypeScript type is `1 | 2` rather than `number`.
PayHalf = Literal[1, 2]
# A day of the month; days past the end of a short month mean its last day (DATA_MODEL §6.1).
DayOfMonth = Annotated[int, Field(ge=1, le=31)]


class PaymentMethodCreate(RequestModel):
    """POST /api/payment-methods. Every field is required: a new card has no defaults."""

    name: Name
    kind: PaymentMethodKind
    pay_half: PayHalf
    statement_cut_day: DayOfMonth
    due_day: DayOfMonth


class PaymentMethodUpdate(UpdateModel):
    """PATCH /api/payment-methods/{id}. `is_active: false` archives, `true` reactivates."""

    name: Name | None = None
    kind: PaymentMethodKind | None = None
    pay_half: PayHalf | None = None
    statement_cut_day: DayOfMonth | None = None
    due_day: DayOfMonth | None = None
    is_active: bool | None = None


class PaymentMethodRead(BaseModel):
    id: uuid.UUID
    name: str
    kind: PaymentMethodKind
    pay_half: PayHalf
    statement_cut_day: int
    due_day: int
    is_active: bool
    # False once anything was ever recorded on the card: the UI then offers only "Archivar".
    can_delete: bool


class PaymentMethodList(BaseModel):
    items: list[PaymentMethodRead]
