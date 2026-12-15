"""Recovery codes (DATA_MODEL §4): 10 one-time codes per user, for when every device is lost.

Only an HMAC of each code is stored; the codes themselves are returned once, when generated.
These functions only `flush()`; the caller commits (see app/services/auth.py).
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import RecoveryCode, User
from app.security.codes import code_matches, hash_code, new_recovery_code

CODES_PER_USER = 10


@dataclass(frozen=True)
class RecoveryMatch:
    user: User
    code: RecoveryCode


async def count_remaining(db: AsyncSession, user_id: uuid.UUID) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(RecoveryCode)
        .where(RecoveryCode.user_id == user_id, RecoveryCode.used_at.is_(None))
    )
    return count or 0


async def replace_codes(db: AsyncSession, user_id: uuid.UUID) -> list[str]:
    """Delete the user's codes (used or not) and create a new set. Returns the plain codes."""
    await db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id))
    codes = [new_recovery_code() for _ in range(CODES_PER_USER)]
    # `add_all` takes a list; a list comprehension builds one row per code.
    db.add_all([RecoveryCode(user_id=user_id, code_hash=hash_code(code)) for code in codes])
    await db.flush()
    return codes


def _invalid() -> ApiError:
    # Same error for an unknown email and a wrong code: never reveal which emails have accounts.
    return ApiError(422, "invalid_recovery_code")


async def find_usable_code(
    db: AsyncSession,
    email: str,
    code: str,
    *,
    for_update: bool = False,
) -> RecoveryMatch:
    """The user and the unused code row that match, or 422 `invalid_recovery_code`.

    `for_update=True` locks the user's unused codes until the transaction ends, so the same code
    can't be used twice by two recoveries running at the same time.
    """
    user = await db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise _invalid()
    statement = select(RecoveryCode).where(
        RecoveryCode.user_id == user.id, RecoveryCode.used_at.is_(None)
    )
    if for_update:
        statement = statement.with_for_update()
    # At most 10 rows: compare each one in constant time (DATA_MODEL §4) instead of a WHERE.
    for row in await db.scalars(statement):
        if code_matches(code, row.code_hash):
            return RecoveryMatch(user=user, code=row)
    raise _invalid()


async def mark_used(db: AsyncSession, code: RecoveryCode, now: datetime | None = None) -> None:
    code.used_at = now or datetime.now(UTC)
    await db.flush()
