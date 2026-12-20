"""Purchases in installments ("compras a meses", meses sin intereses)."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.mixins import DomainMixin
from app.models.recurrence import first_of_month


class InstallmentPlan(DomainMixin, Base):
    __tablename__ = "installment_plans"
    __table_args__ = (
        CheckConstraint("total_amount > 0", name="total_amount_positive"),
        CheckConstraint("installment_count > 0", name="installment_count_positive"),
        CheckConstraint("installment_amount > 0", name="installment_amount_positive"),
        CheckConstraint("payoff_amount_override > 0", name="payoff_amount_positive"),
        first_of_month("first_charge_month"),
        first_of_month("paid_off_month"),
        # Paid off ⇒ the amount paid is known (DATA_MODEL §5).
        CheckConstraint(
            "paid_off_month IS NULL OR payoff_amount_override IS NOT NULL",
            name="paid_off_has_amount",
        ),
        # ... and the payoff month is one of the plan's months.
        CheckConstraint(
            "paid_off_month IS NULL OR (paid_off_month >= first_charge_month AND paid_off_month"
            " <= first_charge_month + make_interval(months => installment_count - 1))",
            name="paid_off_within_plan",
        ),
    )

    name: Mapped[str] = mapped_column(Text)
    responsible_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    # Always a card: cash/debit has no installments.
    payment_method_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("payment_methods.id"), index=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("categories.id"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    installment_count: Mapped[int] = mapped_column(SmallInteger)
    # Stored, not derived: banks round, so count × amount may differ from the total by cents.
    installment_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    first_charge_month: Mapped[date] = mapped_column(Date)  # may be in the past
    # The bank's payoff quote; once paid off, the amount actually paid.
    payoff_amount_override: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    # Liquidated early: this month charges the payoff amount, later months nothing (§6.2).
    paid_off_month: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
