"""Step 1 of every passkey flow: get a challenge and the WebAuthn options."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ClientIp
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.auth import ChallengeCreate, ChallengeRead, RegisterChallengeCreate
from app.services import auth, rate_limits
from app.services.rate_limits import AuthAction

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/challenges",
    status_code=201,
    response_model=ChallengeRead,
    responses={
        409: {"model": ErrorResponse},
        410: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def create_challenge(
    body: ChallengeCreate,
    db: Annotated[AsyncSession, Depends(get_session)],
    ip: ClientIp,
) -> ChallengeRead:
    # `isinstance` tells which member of the union Pydantic picked (by `purpose`).
    if isinstance(body, RegisterChallengeCreate):
        await rate_limits.check_and_record(db, AuthAction.REGISTER, ip)
        options = await auth.start_invite_registration(db, body.invite_token)
    else:
        await rate_limits.check_and_record(db, AuthAction.LOGIN, ip)
        options = await auth.start_login(db)
    return ChallengeRead(options=options)
