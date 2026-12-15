"""Shared route dependencies: the session cookie and `current_user` (the FastAPI `[Authorize]`).

Usage in a route:

    @router.get("/me")
    async def read_me(user: CurrentUser) -> MeRead: ...
"""

from typing import Annotated

from fastapi import Depends, Request, Response
from fastapi.security import APIKeyCookie
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import User
from app.services import sessions
from app.services.sessions import SESSION_LIFETIME, ActiveSession

# The `__Host-` prefix makes browsers accept the cookie only if it is Secure, has Path=/ and no
# Domain: it can't be set or overwritten by another subdomain.
SESSION_COOKIE_NAME = "__Host-yg_session"

# Reads the cookie and documents it in OpenAPI as the auth scheme (the lock icon in /api/docs).
# auto_error=False: a missing cookie gives None, so we can answer with our own 401 format.
_session_cookie = APIKeyCookie(name=SESSION_COOKIE_NAME, auto_error=False)


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        path="/",
        secure=True,
        httponly=True,
        samesite="strict",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME, path="/", secure=True, httponly=True, samesite="strict"
    )


async def optional_session(
    response: Response,
    token: Annotated[str | None, Depends(_session_cookie)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ActiveSession | None:
    """The caller's session, or None when signed out (for routes that work either way)."""
    if not token:
        return None
    active = await sessions.find_active_session(db, token)
    if active is not None and active.extended:
        await db.commit()
        # Renew the cookie too, or the browser would drop it 60 days after login anyway.
        set_session_cookie(response, token)
    return active


async def current_session(
    active: Annotated[ActiveSession | None, Depends(optional_session)],
) -> ActiveSession:
    if active is None:
        raise ApiError(401, "not_authenticated")
    return active


async def current_user(active: Annotated[ActiveSession, Depends(current_session)]) -> User:
    return active.user


OptionalSession = Annotated[ActiveSession | None, Depends(optional_session)]
CurrentSession = Annotated[ActiveSession, Depends(current_session)]
CurrentUser = Annotated[User, Depends(current_user)]


def client_ip(request: Request) -> str:
    """The caller's IP address, for rate limits."""
    if get_settings().trust_proxy_headers:
        # "client, proxy1, proxy2": the first entry is the original client.
        forwarded = request.headers.get("x-forwarded-for", "")
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"


ClientIp = Annotated[str, Depends(client_ip)]
