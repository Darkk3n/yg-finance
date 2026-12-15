"""Rate limits for the auth endpoints (DATA_MODEL §4): at most MAX_ATTEMPTS requests per client IP
and action in a sliding WINDOW, else `429 rate_limited`.

Every request counts, successful or not (a normal login is 2 requests: challenge + answer), so the
limit is generous for people and tight for scripts guessing invite tokens or recovery codes.
"""

import enum
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import AuthAttempt

WINDOW = timedelta(minutes=10)
MAX_ATTEMPTS = 20
# Rows older than this are deleted as new attempts come in (housekeeping, no cron needed).
RETENTION = timedelta(days=1)


class AuthAction(enum.StrEnum):
    LOGIN = "login"
    REGISTER = "register"  # invite check, register challenge, POST /api/users
    RECOVERY = "recovery"  # recovery challenge, POST /api/recoveries


async def check_and_record(
    db: AsyncSession,
    action: AuthAction,
    client_ip: str,
    now: datetime | None = None,
) -> None:
    """Raise 429 if this client is over the limit; otherwise record the attempt.

    Commits right away, so the attempt counts even if the request fails afterwards.
    """
    now = now or datetime.now(UTC)
    recent = await db.scalar(
        select(func.count())
        .select_from(AuthAttempt)
        .where(
            AuthAttempt.action == action,
            AuthAttempt.client_ip == client_ip,
            AuthAttempt.created_at > now - WINDOW,
        )
    )
    if recent is not None and recent >= MAX_ATTEMPTS:
        # Blocked requests aren't recorded, so the client is let in again once WINDOW passes.
        raise ApiError(429, "rate_limited")
    await db.execute(delete(AuthAttempt).where(AuthAttempt.created_at < now - RETENTION))
    db.add(AuthAttempt(action=action, client_ip=client_ip, created_at=now))
    await db.commit()
