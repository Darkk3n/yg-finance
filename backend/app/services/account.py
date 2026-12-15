"""Mi cuenta: the signed-in user's name and passkeys (adding one is a WebAuthn flow, in auth.py).

Every function takes the caller's user id from the session and filters by it, so another user's
passkey id answers 404, exactly like one that doesn't exist (API.md §7). Each function is one
complete change and commits.
"""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import Passkey, User


async def update_me(db: AsyncSession, user: User, changes: dict[str, Any]) -> User:
    """Apply a PATCH: `changes` holds only the fields the client sent."""
    # `setattr(obj, "name", value)` is `obj.name = value` with the attribute name in a variable
    # (reflection's PropertyInfo.SetValue in C#). The schema allows only editable fields.
    for field, value in changes.items():
        setattr(user, field, value)
    await db.commit()
    return user


async def list_passkeys(db: AsyncSession, user_id: uuid.UUID) -> list[Passkey]:
    result = await db.scalars(
        select(Passkey).where(Passkey.user_id == user_id).order_by(Passkey.created_at)
    )
    return list(result)


async def _get_own_passkey(db: AsyncSession, user_id: uuid.UUID, passkey_id: uuid.UUID) -> Passkey:
    passkey = await db.scalar(
        select(Passkey).where(Passkey.id == passkey_id, Passkey.user_id == user_id)
    )
    if passkey is None:
        raise ApiError(404, "not_found")
    return passkey


async def update_passkey(
    db: AsyncSession, user_id: uuid.UUID, passkey_id: uuid.UUID, changes: dict[str, Any]
) -> Passkey:
    passkey = await _get_own_passkey(db, user_id, passkey_id)
    for field, value in changes.items():
        setattr(passkey, field, value)
    await db.commit()
    return passkey


async def delete_passkey(db: AsyncSession, user_id: uuid.UUID, passkey_id: uuid.UUID) -> None:
    """Delete one of the user's passkeys, never the last one (409 `last_passkey`).

    Sessions that signed in with it stay valid; their `passkey_id` becomes NULL (ON DELETE SET
    NULL), and the deleted passkey can no longer sign in anywhere.
    """
    # FOR UPDATE locks all of the user's passkeys until the commit: two deletes at the same time
    # (phone and laptop) can't both see "2 left" and remove both.
    result = await db.scalars(select(Passkey).where(Passkey.user_id == user_id).with_for_update())
    own = list(result)
    # `next(generator, None)`: the first match or None (LINQ's FirstOrDefault).
    passkey = next((item for item in own if item.id == passkey_id), None)
    if passkey is None:
        raise ApiError(404, "not_found")
    if len(own) == 1:
        raise ApiError(409, "last_passkey")
    await db.delete(passkey)
    await db.commit()
