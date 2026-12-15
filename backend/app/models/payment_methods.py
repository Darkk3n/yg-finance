"""Cards ("tarjetas" in the UI): credit and store cards. Cash/debit is not one (DATA_MODEL §5.0)."""

import enum

from sqlalchemy import CheckConstraint, Enum, Index, SmallInteger, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.mixins import DomainMixin


class PaymentMethodKind(enum.StrEnum):
    """Postgres enum `payment_method_kind`. A label only: it changes no behavior."""

    CREDIT_CARD = "credit_card"  # "Crédito"
    STORE_CARD = "store_card"  # "Departamental"


class PaymentMethod(DomainMixin, Base):
    __tablename__ = "payment_methods"
    __table_args__ = (
        CheckConstraint("pay_half IN (1, 2)", name="pay_half"),
        CheckConstraint("statement_cut_day BETWEEN 1 AND 31", name="statement_cut_day"),
        CheckConstraint("due_day BETWEEN 1 AND 31", name="due_day"),
        # One name per household, ignoring case, among cards not deleted: "bbva" clashes with
        # "BBVA", but a deleted card's name can be used again. Archived cards still count.
        Index(
            "uq_payment_methods_household_id_name",
            "household_id",
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    name: Mapped[str] = mapped_column(Text)
    kind: Mapped[PaymentMethodKind] = mapped_column(
        Enum(
            PaymentMethodKind,
            name="payment_method_kind",
            values_callable=lambda members: [member.value for member in members],
        )
    )
    # The quincena this card is always paid in: 1 = the 15th, 2 = the last day of the month.
    pay_half: Mapped[int] = mapped_column(SmallInteger)
    # A purchase on or after this day lands on the next statement (DATA_MODEL §6.1).
    statement_cut_day: Mapped[int] = mapped_column(SmallInteger)
    # Only used to warn, at card setup, when pay_half would pay late.
    due_day: Mapped[int] = mapped_column(SmallInteger)
    # Archived cards (false) leave the pickers but keep their history.
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
