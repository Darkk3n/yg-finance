"""Households and invites.

Creating them is only done by the CLI (app/cli.py); the API only checks an invite
(`find_usable_invite`) when someone opens the link and registers.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.errors import ApiError
from app.models import Household, Invite, User
from app.security.codes import hash_code, new_invite_token
from app.services import categories

DEFAULT_INVITE_DAYS = 7

# Fixed namespace for `user_id_for_invite`; any constant UUID works, it must just never change.
_USER_ID_NAMESPACE = uuid.UUID("4480635a-8a6b-4b07-84f2-13e23733e1af")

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
    await categories.seed_default_categories(session, household.id)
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


def user_id_for_invite(invite_id: uuid.UUID) -> uuid.UUID:
    """The id the invited person's user will get.

    It is also their WebAuthn user handle, which the browser needs *before* the user exists.
    Deriving it from the invite (uuid5 = a hash of namespace + name) gives the same value on every
    attempt, so a retried registration replaces the passkey on the device instead of leaving an
    orphan next to it.
    """
    return uuid.uuid5(_USER_ID_NAMESPACE, str(invite_id))


async def find_usable_invite(
    session: AsyncSession,
    token: str,
    *,
    for_update: bool = False,
) -> Invite:
    """The invite for a link token, or an ApiError saying why it can't be used.

    `for_update=True` locks the row until the transaction ends, so two registrations with the
    same link can't both succeed.
    """
    statement = select(Invite).where(Invite.code_hash == hash_code(token))
    if for_update:
        statement = statement.with_for_update()
    invite = await session.scalar(statement)
    if invite is None:
        raise ApiError(422, "invite_invalid")
    if invite.used_at is not None:
        raise ApiError(409, "invite_used")
    if invite.expires_at <= datetime.now(UTC):
        raise ApiError(410, "invite_expired")
    # Someone already registered with this email (e.g. a second invite to the same person).
    if await session.scalar(select(User.id).where(User.email == invite.email)) is not None:
        raise ApiError(409, "invite_used")
    return invite
