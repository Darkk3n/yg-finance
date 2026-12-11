"""Creating households and invites. Used by the CLI (app/cli.py); there is no endpoint for it."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Household, Invite
from app.security.codes import hash_code, new_invite_token

DEFAULT_INVITE_DAYS = 7

_email_adapter = TypeAdapter(EmailStr)


def normalize_email(email: str) -> str:
    """Validate the address and store it lowercase (users.email has a lowercase CHECK)."""
    return _email_adapter.validate_python(email.strip()).lower()


@dataclass(frozen=True)
class CreatedInvite:
    invite: Invite
    token: str  # only returned here, never stored; the database keeps its HMAC

    @property
    def link(self) -> str:
        return f"{get_settings().app_url.rstrip('/')}/invite/{self.token}"


async def create_household(session: AsyncSession, name: str) -> Household:
    household = Household(name=name.strip())
    session.add(household)
    await session.flush()  # sends the INSERT, so the database-generated id is available
    return household


async def list_households(session: AsyncSession) -> list[Household]:
    result = await session.scalars(select(Household).order_by(Household.created_at))
    return list(result)


async def create_invite(
    session: AsyncSession,
    household_id: uuid.UUID,
    email: str,
    days: int = DEFAULT_INVITE_DAYS,
) -> CreatedInvite:
    if days < 1:
        raise ValueError("days must be at least 1")
    token = new_invite_token()
    invite = Invite(
        household_id=household_id,
        email=normalize_email(email),
        code_hash=hash_code(token),
        expires_at=datetime.now(UTC) + timedelta(days=days),
    )
    session.add(invite)
    await session.flush()
    return CreatedInvite(invite=invite, token=token)
