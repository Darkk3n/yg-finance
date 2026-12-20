"""Incomes ("ingresos"): salary, aguinaldo, vouchers. Optional per person (DATA_MODEL §9)."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.mixins import DomainMixin
from app.models.recurrence import RECURRENCE_KIND, RecurrenceKind, recurrence_checks


class Income(DomainMixin, Base):
    __tablename__ = "incomes"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        *recurrence_checks(),
    )

    # Who receives it: it counts in that person's forecast only.
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(Text)
    # Money is NUMERIC(12,2) ↔ Decimal, never float (CLAUDE.md). Per occurrence: a salary paid
    # every quincena stores the amount of one quincena.
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    recurrence: Mapped[RecurrenceKind] = mapped_column(RECURRENCE_KIND)
    pay_half: Mapped[int | None] = mapped_column(SmallInteger)
    start_month: Mapped[date] = mapped_column(Date)
    end_month: Mapped[date | None] = mapped_column(Date)  # inclusive; NULL = no end
    # An amount change ends the old row and adds a new one pointing back to it (its Historial).
    replaces_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("incomes.id"))
    notes: Mapped[str | None] = mapped_column(Text)
