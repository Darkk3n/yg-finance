"""The caller's household (singular: a user belongs to exactly one, so no id in the URL)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.household import HouseholdRead, MemberRead, PendingInviteRead
from app.services import households

router = APIRouter(
    prefix="/household", tags=["household"], responses={401: {"model": ErrorResponse}}
)


@router.get("", response_model=HouseholdRead)
async def read_household(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> HouseholdRead:
    overview = await households.get_overview(db, user.household_id)
    return HouseholdRead(
        id=overview.household.id,
        name=overview.household.name,
        members=[
            MemberRead.model_validate(member, from_attributes=True) for member in overview.members
        ],
        pending_invites=[
            PendingInviteRead.model_validate(invite, from_attributes=True)
            for invite in overview.pending_invites
        ],
    )
