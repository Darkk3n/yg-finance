"""The signed-in user's own resources (API.md §2: `/api/me`, never `/api/users/{id}`)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentSession
from app.db import get_session
from app.errors import ErrorResponse
from app.schemas.auth import NewRecoveryCodesRead, RecoveryCodesRead
from app.services import auth, recovery_codes

# Every route here needs a session: `CurrentSession` in each signature answers 401 without one.
router = APIRouter(prefix="/me", tags=["me"], responses={401: {"model": ErrorResponse}})


@router.get("/recovery-codes", response_model=RecoveryCodesRead)
async def read_recovery_codes(
    current: CurrentSession,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> RecoveryCodesRead:
    remaining = await recovery_codes.count_remaining(db, current.user.id)
    return RecoveryCodesRead(remaining=remaining)


@router.post(
    "/recovery-codes",
    status_code=201,
    response_model=NewRecoveryCodesRead,
    responses={403: {"model": ErrorResponse}},
)
async def create_recovery_codes(
    current: CurrentSession,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> NewRecoveryCodesRead:
    """Replace the set. Needs a passkey check in the last 5 minutes (else 403 reauth_required)."""
    codes = await auth.generate_recovery_codes(db, current.session)
    return NewRecoveryCodesRead(codes=codes)
