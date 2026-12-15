"""Columns every domain table shares (DATA_MODEL §2): household scope, audit columns, soft delete.

A mixin is a class whose columns are copied into each model that inherits it, like an abstract
base entity in EF Core (`abstract class AuditedEntity`), but without its own table.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column

UUID_DEFAULT = text("gen_random_uuid()")


class DomainMixin:
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    # Every query filters by it (CLAUDE.md non-negotiable rules), so it is indexed.
    household_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("households.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # `onupdate`: SQLAlchemy sets it on every UPDATE it sends (no database trigger needed).
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # From the session, never from the request body. NULL for rows the system created (seed data).
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    # Soft delete: queries add `deleted_at IS NULL`.
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
