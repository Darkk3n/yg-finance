"""Local-development shortcuts (setting DEV_LOGIN; see app/config.py).

They skip the passkey and invite rules on purpose, so every caller must check
`get_settings().dev_login` first: the dev router (app/api/dev.py) and the CLI (app/cli.py) do.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import User
from app.services import sessions
from app.services.invites import normalize_email
from app.services.sessions import CreatedSession


async def create_user(
    db: AsyncSession, household_id: uuid.UUID, email: str, display_name: str
) -> User:
    """A user with no passkey and no invite (they can add a passkey later in Mi cuenta)."""
    user = User(
        household_id=household_id,
        email=normalize_email(email),
        display_name=display_name.strip(),
    )
    db.add(user)
    await db.flush()
    return user


async def sign_in_as(
    db: AsyncSession, email: str, user_agent: str | None
) -> tuple[User, CreatedSession]:
    """A normal session for the user with this email, without any passkey check."""
    user = await db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        raise ApiError(404, "not_found")
    created = await sessions.create_session(db, user.id, user_agent)
    await db.commit()
    return user, created
