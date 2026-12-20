"""Request and response bodies for incomes (`/api/incomes`; "ingresos" in the UI)."""

import uuid
from decimal import Decimal

from pydantic import BaseModel

from app.models import RecurrenceKind
from app.schemas.common import Money, Month, Name, Notes, PayHalf, RequestModel, UpdateModel


class IncomeCreate(RequestModel):
    """POST /api/incomes.

    `pay_half` is needed for `monthly` and `one_time` and ignored for `every_pay_period`;
    `end_month` is ignored for `one_time` (a single month). The service applies these rules,
    because a PATCH must follow them too.
    """

    user_id: uuid.UUID  # who receives it ("Lo recibe"); a member of the caller's household
    name: Name
    amount: Money  # per occurrence: a salary paid every quincena stores one quincena
    recurrence: RecurrenceKind
    pay_half: PayHalf | None = None
    start_month: Month
    end_month: Month | None = None  # inclusive; null = "Sin fin"
    notes: Notes | None = None


class IncomeUpdate(UpdateModel):
    """PATCH /api/incomes/{id}. Sending `amount` is "Corregir": a fix in place, with no history.
    A real change of amount is `POST /api/incomes/{id}/amount-changes`."""

    nullable_fields = frozenset({"pay_half", "end_month", "notes"})

    user_id: uuid.UUID | None = None
    name: Name | None = None
    amount: Money | None = None
    recurrence: RecurrenceKind | None = None
    pay_half: PayHalf | None = None
    start_month: Month | None = None
    end_month: Month | None = None
    notes: Notes | None = None


class AmountChangeCreate(RequestModel):
    """POST /api/incomes/{id}/amount-changes: "¿Cambió el monto?" → "Cambiar desde <mes>"."""

    amount: Money
    effective_month: Month  # the first month with the new amount


class IncomeRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    amount: Decimal
    recurrence: RecurrenceKind
    pay_half: PayHalf | None
    start_month: Month
    end_month: Month | None
    notes: str | None
    # The row this one replaced after an amount change; not null ⇒ it has a Historial.
    replaces_id: uuid.UUID | None
    # Its last month is before this month: listed under "Terminados".
    is_ended: bool


class IncomeList(BaseModel):
    items: list[IncomeRead]
