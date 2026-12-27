"""Request and response bodies for recurring expenses (`/api/recurring-expenses`; "gastos fijos"
in the UI)."""

import uuid
from decimal import Decimal

from pydantic import BaseModel

from app.models import RecurrenceKind
from app.schemas.common import Money, Month, Name, Notes, PayHalf, RequestModel, UpdateModel


class RecurringExpenseCreate(RequestModel):
    """POST /api/recurring-expenses.

    With a card, `pay_half` is ignored (it's the card's) and `every_pay_period` is refused;
    without one, the rules are those of incomes. The service applies them, because a PATCH must
    follow them too.
    """

    name: Name
    amount: Money  # per occurrence
    # Who it's for. `null` = "Ambos", so it has no default: leaving it out by accident would
    # silently share the expense. In Pydantic, `X | None` without a default is required.
    responsible_user_id: uuid.UUID | None
    category_id: uuid.UUID | None = None
    payment_method_id: uuid.UUID | None = None  # null = "Efectivo / débito"
    recurrence: RecurrenceKind
    pay_half: PayHalf | None = None
    start_month: Month
    end_month: Month | None = None  # inclusive; null = "Sin fin"
    covers_category_id: uuid.UUID | None = None  # "Es un fondo apartado" → "Cubre"
    notes: Notes | None = None


class RecurringExpenseUpdate(UpdateModel):
    """PATCH /api/recurring-expenses/{id}. Sending `amount` is "Corregir": a fix in place, with no
    history. A real change of amount is `POST /api/recurring-expenses/{id}/amount-changes`."""

    nullable_fields = frozenset(
        {
            "responsible_user_id",
            "category_id",
            "payment_method_id",
            "pay_half",
            "end_month",
            "covers_category_id",
            "notes",
        }
    )

    name: Name | None = None
    amount: Money | None = None
    responsible_user_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    payment_method_id: uuid.UUID | None = None
    recurrence: RecurrenceKind | None = None
    pay_half: PayHalf | None = None
    start_month: Month | None = None
    end_month: Month | None = None
    covers_category_id: uuid.UUID | None = None
    notes: Notes | None = None


class RecurringExpenseRead(BaseModel):
    id: uuid.UUID
    name: str
    amount: Decimal
    responsible_user_id: uuid.UUID | None
    # Names come along because a deleted category leaves `GET /api/categories`, but the items
    # that have it keep showing its name (UI_DESIGN §4.12).
    category_id: uuid.UUID | None
    category_name: str | None
    payment_method_id: uuid.UUID | None
    recurrence: RecurrenceKind
    pay_half: PayHalf | None
    start_month: Month
    end_month: Month | None
    covers_category_id: uuid.UUID | None
    covers_category_name: str | None
    notes: str | None
    # The row this one replaced after an amount change; not null ⇒ it has a Historial.
    replaces_id: uuid.UUID | None
    # Its last month is before this month: listed under "Terminados".
    is_ended: bool


class RecurringExpenseList(BaseModel):
    items: list[RecurringExpenseRead]
