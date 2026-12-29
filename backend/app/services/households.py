"""The caller's household, as Mi cuenta › Hogar shows it: members and pending invites."""

import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import periods
from app.errors import ApiError
from app.models import Household, Invite, User


@dataclass(frozen=True)
class HouseholdOverview:
    household: Household
    members: list[User]
    pending_invites: list[Invite]


async def get_overview(db: AsyncSession, household_id: uuid.UUID) -> HouseholdOverview:
    household = await db.get_one(Household, household_id)
    members = list(
        await db.scalars(
            select(User).where(User.household_id == household_id).order_by(User.created_at)
        )
    )
    unused = await db.scalars(
        select(Invite)
        .where(Invite.household_id == household_id, Invite.used_at.is_(None))
        .order_by(Invite.expires_at.desc())
    )
    # One row per invited email, the newest (a lapsed invite is usually re-sent with the CLI),
    # and none for someone who already registered. A dict keeps insertion order, like C#'s
    # Dictionary in practice; `setdefault` stores only the first invite seen for each email.
    member_emails = {member.email for member in members}  # a set comprehension
    latest_by_email: dict[str, Invite] = {}
    for invite in unused:
        if invite.email not in member_emails:
            latest_by_email.setdefault(invite.email, invite)
    return HouseholdOverview(
        household=household,
        members=members,
        pending_invites=list(latest_by_email.values()),
    )


async def today(db: AsyncSession, household_id: uuid.UUID) -> date:
    """Today in the household's time zone (DATA_MODEL §2: America/Mexico_City)."""
    household = await db.get_one(Household, household_id)
    return periods.today(household.timezone)


async def current_month(db: AsyncSession, household_id: uuid.UUID) -> date:
    """This month in the household's time zone (DATA_MODEL §2: America/Mexico_City)."""
    household = await db.get_one(Household, household_id)
    return periods.current_month(household.timezone)


async def check_member(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, *, field: str
) -> None:
    """A user id sent in the body (as `field`) must be someone in the caller's household."""
    member = await db.scalar(
        select(User.id).where(User.id == user_id, User.household_id == household_id)
    )
    if member is None:
        raise ApiError.invalid_field(field, "not_in_household")
