"""Request and response bodies for installment plans (`/api/installment-plans`; "compras a meses"
in the UI)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field

from app.schemas.common import Money, Month, Name, Notes, RequestModel, UpdateModel

# Limits far beyond any real plan. They keep the months calculated from these inside what
# `date` (year 9999) and SMALLINT can hold.
InstallmentCount = Annotated[int, Field(ge=1, le=120)]
ChargeMonth = Annotated[Month, Field(ge=date(2000, 1, 1), le=date(2100, 12, 1))]


class InstallmentPlanCreate(RequestModel):
    """POST /api/installment-plans.

    `installment_amount` is sent, not calculated: banks round differently, so
    `installment_count × installment_amount` may differ from `total_amount`.
    """

    name: Name
    # Who it's for. `null` = "Ambos", so it must be sent (as in recurring expenses).
    responsible_user_id: uuid.UUID | None
    payment_method_id: uuid.UUID  # always a card
    category_id: uuid.UUID | None = None
    total_amount: Money
    installment_count: InstallmentCount
    installment_amount: Money
    first_charge_month: ChargeMonth  # may be in the past, for a plan already running
    notes: Notes | None = None


class InstallmentPlanUpdate(UpdateModel):
    """PATCH /api/installment-plans/{id}: edits the plan in place. Paying it off is `/payoff`."""

    nullable_fields = frozenset({"responsible_user_id", "category_id", "notes"})

    name: Name | None = None
    responsible_user_id: uuid.UUID | None = None
    payment_method_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    total_amount: Money | None = None
    installment_count: InstallmentCount | None = None
    installment_amount: Money | None = None
    first_charge_month: ChargeMonth | None = None
    notes: Notes | None = None


class PayoffPut(RequestModel):
    """PUT /api/installment-plans/{id}/payoff ("Liquidar")."""

    month: Month  # one of the plan's months; its installment is replaced by `amount`
    amount: Money


class InstallmentPlanRead(BaseModel):
    id: uuid.UUID
    name: str
    responsible_user_id: uuid.UUID | None
    payment_method_id: uuid.UUID
    # The name comes along because a deleted category leaves `GET /api/categories`.
    category_id: uuid.UUID | None
    category_name: str | None
    total_amount: Decimal
    installment_count: int
    installment_amount: Decimal
    first_charge_month: Month
    paid_off_month: Month | None
    payoff_amount: Decimal | None  # what was paid to settle it; null unless paid off
    notes: str | None
    created_at: datetime
    created_by_user_id: uuid.UUID | None  # "Registrado por"
    # Calculated (app/installments.py):
    last_month: Month  # of the contract, even if paid off earlier
    charges_done: int
    remaining_count: int
    remaining_amount: Decimal
    next_charge_month: Month | None  # null when paid off or finished
    is_ended: bool  # listed under "Terminados y liquidados"


class CardMonthlyTotal(BaseModel):
    payment_method_id: uuid.UUID
    monthly_amount: Decimal


class InstallmentPlanSummary(BaseModel):
    """The card at the top of the list, and each card group's "al mes". Full amounts, not shares."""

    remaining_amount: Decimal  # "Por pagar"
    monthly_amount: Decimal  # "Al mes": installments charged this month (payoffs not included)
    active_count: int  # "Planes activos"
    monthly_by_card: list[CardMonthlyTotal]  # only cards with installments this month


class InstallmentPlanList(BaseModel):
    items: list[InstallmentPlanRead]
    summary: InstallmentPlanSummary
