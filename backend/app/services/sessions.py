"""Signed-in sessions: create, look up (with sliding expiry) and revoke.

These functions only `flush()`; the caller decides when to commit, so a session can be created
in the same transaction as, say, the user's first passkey (step 2d).
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Session, User
from app.security.sessions import hash_session_token, new_session_token

SESSION_LIFETIME = timedelta(days=60)
# Extend the session at most once an hour, so normal use doesn't write to the DB on every request.
SLIDE_INTERVAL = timedelta(hours=1)
MAX_USER_AGENT_LENGTH = 512


@dataclass(frozen=True)
class CreatedSession:
    session: Session
    token: str  # goes into the cookie; never stored, the database keeps its hash


@dataclass(frozen=True)
class ActiveSession:
    session: Session
    user: User
    extended: bool  # True when this lookup moved expires_at forward (the cookie must be renewed)


def _now() -> datetime:
    return datetime.now(UTC)


async def create_session(
    db: AsyncSession,
    user_id: uuid.UUID,
    user_agent: str | None = None,
    now: datetime | None = None,
    *,
    passkey_id: uuid.UUID | None = None,
) -> CreatedSession:
    """`passkey_id`: the passkey the user just signed in with (keyword-only, after the `*`)."""
    now = now or _now()
    token = new_session_token()
    session = Session(
        user_id=user_id,
        passkey_id=passkey_id,
        token_hash=hash_session_token(token),
        user_agent=user_agent[:MAX_USER_AGENT_LENGTH] if user_agent else None,
        last_seen_at=now,
        expires_at=now + SESSION_LIFETIME,
        reauthenticated_at=now,  # every session starts right after a passkey check
    )
    db.add(session)
    await db.flush()
    return CreatedSession(session=session, token=token)


async def find_active_session(
    db: AsyncSession,
    token: str,
    now: datetime | None = None,
) -> ActiveSession | None:
    """The session and user for a cookie token, or None if unknown, revoked or expired."""
    now = now or _now()
    statement = (
        select(Session, User)
        .join(User, User.id == Session.user_id)
        .where(
            Session.token_hash == hash_session_token(token),
            Session.revoked_at.is_(None),
            Session.expires_at > now,
        )
    )
    row = (await db.execute(statement)).one_or_none()
    if row is None:
        return None
    session, user = row  # a Row is a tuple: unpack the (Session, User) pair

    extended = now - session.last_seen_at >= SLIDE_INTERVAL
    if extended:
        session.last_seen_at = now
        session.expires_at = now + SESSION_LIFETIME
        await db.flush()
    return ActiveSession(session=session, user=user, extended=extended)


async def revoke_session(db: AsyncSession, session: Session, now: datetime | None = None) -> None:
    session.revoked_at = now or _now()
    await db.flush()
