"""Step 1 of every passkey flow (get a challenge and the WebAuthn options), and the answer to a
reauth challenge."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ClientIp, CurrentSession, OptionalSession
from app.db import get_session
from app.errors import ApiError, ErrorResponse
from app.schemas.auth import (
    ChallengeCreate,
    ChallengeRead,
    LoginChallengeCreate,
    ReauthCreate,
    RegisterChallengeCreate,
)
from app.services import auth, rate_limits
from app.services.rate_limits import AuthAction

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/challenges",
    status_code=201,
    response_model=ChallengeRead,
    responses={
        401: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        410: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def create_challenge(
    body: ChallengeCreate,
    db: Annotated[AsyncSession, Depends(get_session)],
    ip: ClientIp,
    active: OptionalSession,
) -> ChallengeRead:
    # `isinstance` tells which member of the union Pydantic picked (by `purpose`).
    if isinstance(body, RegisterChallengeCreate):
        # `match` on a string works like a C# `switch` statement (no fall-through).
        match body.flow:
            case "invite":
                await rate_limits.check_and_record(db, AuthAction.REGISTER, ip)
                # The model validator guarantees it is set; `assert` tells the type checker.
                assert body.invite_token is not None
                options = await auth.start_invite_registration(db, body.invite_token)
            case "recovery":
                await rate_limits.check_and_record(db, AuthAction.RECOVERY, ip)
                assert body.email is not None and body.recovery_code is not None
                options = await auth.start_recovery(db, body.email, body.recovery_code)
            case "add_passkey":  # one more passkey for the signed-in user
                if active is None:
                    raise ApiError(401, "not_authenticated")
                options = await auth.start_add_passkey(db, active.user)
    elif isinstance(body, LoginChallengeCreate):
        await rate_limits.check_and_record(db, AuthAction.LOGIN, ip)
        options = await auth.start_login(db)
    else:  # reauth: only inside a session
        if active is None:
            raise ApiError(401, "not_authenticated")
        options = await auth.start_reauth(db, active.user)
    return ChallengeRead(options=options)


@router.post(
    "/reauth",
    status_code=204,
    responses={401: {"model": ErrorResponse}},
)
async def create_reauth(
    body: ReauthCreate,
    current: CurrentSession,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """Fresh passkey check: lets this session generate new recovery codes for 5 minutes."""
    await auth.reauthenticate(db, current.session, body.credential)
