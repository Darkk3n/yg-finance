"""Registering: accepting an invite creates the user (there is no other sign-up)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ClientIp, set_session_cookie
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.auth import UserCreate, UserRead
from app.services import auth, rate_limits
from app.services.rate_limits import AuthAction

router = APIRouter(prefix="/users", tags=["auth"])


@router.post(
    "",
    status_code=201,
    response_model=UserRead,
    responses={
        409: {"model": ErrorResponse},
        410: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def create_user(
    body: UserCreate,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_session)],
    ip: ClientIp,
    user_agent: Annotated[str | None, Header()] = None,  # reads the User-Agent header
) -> UserRead:
    await rate_limits.check_and_record(db, AuthAction.REGISTER, ip)
    signed_in = await auth.register_with_invite(
        db,
        invite_token=body.invite_token,
        display_name=body.display_name,
        device_label=body.device_label,
        credential=body.credential,
        user_agent=user_agent,
    )
    set_session_cookie(response, signed_in.token)
    # from_attributes: build the response model by reading the ORM object's attributes.
    return UserRead.model_validate(signed_in.user, from_attributes=True)
