"""Recovering access with a recovery code ("¿Perdiste tus dispositivos?")."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ClientIp, set_session_cookie
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.auth import RecoveryCreate, RecoveryRead
from app.services import auth, rate_limits
from app.services.rate_limits import AuthAction

router = APIRouter(prefix="/recoveries", tags=["auth"])


@router.post(
    "",
    status_code=201,
    response_model=RecoveryRead,
    responses={429: {"model": ErrorResponse}},
)
async def create_recovery(
    body: RecoveryCreate,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_session)],
    ip: ClientIp,
    user_agent: Annotated[str | None, Header()] = None,
) -> RecoveryRead:
    await rate_limits.check_and_record(db, AuthAction.RECOVERY, ip)
    recovered = await auth.recover(
        db,
        email=body.email,
        recovery_code=body.recovery_code,
        device_label=body.device_label,
        credential=body.credential,
        user_agent=user_agent,
    )
    set_session_cookie(response, recovered.signed_in.token)
    user = recovered.signed_in.user
    return RecoveryRead(
        id=user.id,
        display_name=user.display_name,
        email=user.email,
        recovery_codes_remaining=recovered.recovery_codes_remaining,
    )
