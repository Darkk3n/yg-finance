"""Fixed expenses ("gastos fijos"): rent, utilities, subscriptions, set-aside funds."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.mixins import DomainMixin
from app.models.recurrence import RECURRENCE_KIND, RecurrenceKind, recurrence_checks


class RecurringExpense(DomainMixin, Base):
    __tablename__ = "recurring_expenses"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        *recurrence_checks(),
        # A card is paid once a month, so it can't charge every quincena (UI_DESIGN §4.8).
        CheckConstraint(
            "payment_method_id IS NULL OR recurrence <> 'every_pay_period'",
            name="card_not_every_pay_period",
        ),
        # Only cash/debit spending can come out of a set-aside fund (DATA_MODEL §5.0).
        CheckConstraint(
            "covers_category_id IS NULL OR payment_method_id IS NULL", name="fund_is_cash"
        ),
    )

    name: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # per occurrence
    category_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("categories.id"))
    # NULL = paid from the cash/debit bucket (DATA_MODEL §5.0).
    payment_method_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("payment_methods.id"), index=True
    )
    # Who it's for and who pays it; NULL = shared ("Ambos", counted 50/50).
    responsible_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    recurrence: Mapped[RecurrenceKind] = mapped_column(RECURRENCE_KIND)
    # For a card, copied from the card's pay_half when the item is created.
    pay_half: Mapped[int | None] = mapped_column(SmallInteger)
    start_month: Mapped[date] = mapped_column(Date)
    end_month: Mapped[date | None] = mapped_column(Date)  # inclusive; NULL = no end
    # Set-aside fund: cash/debit expenses in this category are paid from it (DATA_MODEL §5.0).
    covers_category_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("categories.id"), index=True
    )
    replaces_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("recurring_expenses.id"))
    notes: Mapped[str | None] = mapped_column(Text)
