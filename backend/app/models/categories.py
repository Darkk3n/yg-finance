"""Expense categories, one list per household (seeded from DATA_MODEL §5.3)."""

from sqlalchemy import Index, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.mixins import DomainMixin


class Category(DomainMixin, Base):
    __tablename__ = "categories"
    __table_args__ = (
        # Same rule as card names: unique ignoring case, among categories not deleted.
        Index(
            "uq_categories_household_id_name",
            "household_id",
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    name: Mapped[str] = mapped_column(Text)
    # The household's shared order, used by the list and every category picker.
    sort_order: Mapped[int] = mapped_column(server_default=text("0"))
