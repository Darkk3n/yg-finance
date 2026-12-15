"""The signed-in user's own resources (API.md §2: `/api/me`, never `/api/users/{id}`)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentSession, CurrentUser
from app.db import get_session
from app.errors import ErrorResponse
from app.models import Passkey, Session
from app.schemas.auth import NewRecoveryCodesRead, RecoveryCodesRead, UserRead
from app.schemas.me import MeUpdate, PasskeyCreate, PasskeyList, PasskeyRead, PasskeyUpdate
from app.services import account, auth, recovery_codes

# Every route here needs a session: `CurrentSession` / `CurrentUser` in each signature answers
# 401 without one.
router = APIRouter(prefix="/me", tags=["me"], responses={401: {"model": ErrorResponse}})


def _passkey_read(passkey: Passkey, session: Session) -> PasskeyRead:
    return PasskeyRead(
        id=passkey.id,
        device_label=passkey.device_label,
        created_at=passkey.created_at,
        last_used_at=passkey.last_used_at,
        is_current=passkey.id == session.passkey_id,
    )


# --- Profile ------------------------------------------------------------------------------


@router.get("", response_model=UserRead)
async def read_me(user: CurrentUser) -> UserRead:
    """Who is signed in. The frontend calls it at startup: 401 means "show the login screen"."""
    return UserRead.model_validate(user, from_attributes=True)


@router.patch("", response_model=UserRead)
async def update_me(
    body: MeUpdate,
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> UserRead:
    # exclude_unset=True: only the fields present in the JSON, not the defaults (API.md §3).
    updated = await account.update_me(db, user, body.model_dump(exclude_unset=True))
    return UserRead.model_validate(updated, from_attributes=True)


# --- Passkeys -----------------------------------------------------------------------------


@router.get("/passkeys", response_model=PasskeyList)
async def list_passkeys(
    current: CurrentSession,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> PasskeyList:
    own = await account.list_passkeys(db, current.user.id)
    return PasskeyList(items=[_passkey_read(passkey, current.session) for passkey in own])


@router.post(
    "/passkeys",
    status_code=201,
    response_model=PasskeyRead,
)
async def create_passkey(
    body: PasskeyCreate,
    current: CurrentSession,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> PasskeyRead:
    """Step 2 of "Agregar llave de acceso" (step 1: a `register` challenge with no invite)."""
    passkey = await auth.add_passkey(
        db, current.session, device_label=body.device_label, credential=body.credential
    )
    return _passkey_read(passkey, current.session)


# `{passkey_id}` in the path fills the parameter of the same name; typed `uuid.UUID`, FastAPI
# parses it (a malformed id is a 422), like `{id:guid}` in an ASP.NET route template.
@router.patch(
    "/passkeys/{passkey_id}",
    response_model=PasskeyRead,
    responses={404: {"model": ErrorResponse}},
)
async def update_passkey(
    passkey_id: uuid.UUID,
    body: PasskeyUpdate,
    current: CurrentSession,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> PasskeyRead:
    passkey = await account.update_passkey(
        db, current.user.id, passkey_id, body.model_dump(exclude_unset=True)
    )
    return _passkey_read(passkey, current.session)


@router.delete(
    "/passkeys/{passkey_id}",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def delete_passkey(
    passkey_id: uuid.UUID,
    current: CurrentSession,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    await account.delete_passkey(db, current.user.id, passkey_id)


# --- Recovery codes -----------------------------------------------------------------------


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
