"""Logging in (create a session) and out (delete the current one)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ClientIp, CurrentSession, clear_session_cookie, set_session_cookie
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.auth import SessionCreate, UserRead
from app.services import auth, rate_limits
from app.services.rate_limits import AuthAction

router = APIRouter(prefix="/sessions", tags=["auth"])


@router.post(
    "",
    status_code=201,
    response_model=UserRead,
    responses={429: {"model": ErrorResponse}},
)
async def create_session(
    body: SessionCreate,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_session)],
    ip: ClientIp,
    user_agent: Annotated[str | None, Header()] = None,
) -> UserRead:
    await rate_limits.check_and_record(db, AuthAction.LOGIN, ip)
    signed_in = await auth.log_in(db, credential=body.credential, user_agent=user_agent)
    set_session_cookie(response, signed_in.token)
    return UserRead.model_validate(signed_in.user, from_attributes=True)


@router.delete(
    "/current",
    status_code=204,
    responses={401: {"model": ErrorResponse}},
)
async def delete_current_session(
    current: CurrentSession,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await auth.log_out(db, current.session)
    clear_session_cookie(response)
