"""Checking an invite link before registering (the "Aceptar invitación" screen)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ClientIp
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.auth import InviteRead
from app.services import auth, rate_limits
from app.services.rate_limits import AuthAction

router = APIRouter(prefix="/invites", tags=["auth"])


@router.get(
    "/{token}",
    response_model=InviteRead,
    responses={
        409: {"model": ErrorResponse},
        410: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def read_invite(
    token: str,
    db: Annotated[AsyncSession, Depends(get_session)],
    ip: ClientIp,
) -> InviteRead:
    await rate_limits.check_and_record(db, AuthAction.REGISTER, ip)
    info = await auth.get_invite_info(db, token)
    return InviteRead(
        email=info.invite.email,
        household_name=info.household.name,
        expires_at=info.invite.expires_at,
    )
