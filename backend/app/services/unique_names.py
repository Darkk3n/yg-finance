"""Turning a clash on a "unique name per household" index into a 409 for the form."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError


async def commit_checking_name(db: AsyncSession, *, index: str, code: str) -> None:
    """Commit; if it breaks the unique index `index`, roll back and raise 409 `code` on "name".

    The database's unique index decides, so two saves at the same moment can't both pass a check
    made beforehand. Like catching DbUpdateException around SaveChangesAsync in EF Core.
    """
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        # `error.orig` is the driver's exception (psycopg); `diag` holds Postgres' error fields.
        constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        if constraint == index:
            raise ApiError(409, code, field="name") from error
        raise
