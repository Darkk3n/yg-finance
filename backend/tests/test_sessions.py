"""Session service and the `current_user` dependency. Needs local Postgres (`pnpm db:up`)."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import SESSION_COOKIE_NAME, CurrentUser
from app.db import get_session
from app.errors import register_error_handlers
from app.models import Household, User
from app.security.sessions import hash_session_token
from app.services import sessions
from app.services.sessions import SESSION_LIFETIME


@pytest.fixture
async def user(db_session: AsyncSession) -> User:
    household = Household(name="Casa")
    db_session.add(household)
    await db_session.flush()
    user = User(household_id=household.id, display_name="Ana", email="ana@example.com")
    db_session.add(user)
    await db_session.flush()
    return user


# --- Service -------------------------------------------------------------------------------


async def test_create_session_stores_only_the_hash(db_session: AsyncSession, user: User) -> None:
    created = await sessions.create_session(db_session, user.id, user_agent="Safari")

    assert created.session.token_hash == hash_session_token(created.token)
    assert created.token not in created.session.token_hash.hex()
    assert created.session.user_agent == "Safari"


async def test_find_returns_session_and_user(db_session: AsyncSession, user: User) -> None:
    created = await sessions.create_session(db_session, user.id)

    active = await sessions.find_active_session(db_session, created.token)

    assert active is not None
    assert active.user.id == user.id
    assert active.extended is False  # just created: no need to extend yet


async def test_unknown_token_finds_nothing(db_session: AsyncSession, user: User) -> None:
    await sessions.create_session(db_session, user.id)

    assert await sessions.find_active_session(db_session, "not-a-real-token") is None


async def test_revoked_session_finds_nothing(db_session: AsyncSession, user: User) -> None:
    created = await sessions.create_session(db_session, user.id)

    await sessions.revoke_session(db_session, created.session)

    assert await sessions.find_active_session(db_session, created.token) is None


async def test_expired_session_finds_nothing(db_session: AsyncSession, user: User) -> None:
    created = await sessions.create_session(db_session, user.id)
    later = datetime.now(UTC) + SESSION_LIFETIME + timedelta(minutes=1)

    assert await sessions.find_active_session(db_session, created.token, now=later) is None


async def test_expiry_slides_after_an_hour(db_session: AsyncSession, user: User) -> None:
    created = await sessions.create_session(db_session, user.id)
    later = datetime.now(UTC) + timedelta(days=10)

    active = await sessions.find_active_session(db_session, created.token, now=later)

    assert active is not None
    assert active.extended is True
    assert active.session.last_seen_at == later
    assert active.session.expires_at == later + SESSION_LIFETIME


async def test_expiry_does_not_slide_within_the_hour(db_session: AsyncSession, user: User) -> None:
    created = await sessions.create_session(db_session, user.id)
    original_expiry = created.session.expires_at
    soon = datetime.now(UTC) + timedelta(minutes=30)

    active = await sessions.find_active_session(db_session, created.token, now=soon)

    assert active is not None
    assert active.extended is False
    assert active.session.expires_at == original_expiry


# --- current_user dependency ---------------------------------------------------------------

demo_app = FastAPI()
register_error_handlers(demo_app)


@demo_app.get("/whoami")
async def whoami(user: CurrentUser) -> dict[str, str]:
    return {"email": user.email}


@pytest.fixture
async def test_client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    demo_app.dependency_overrides[get_session] = override_get_session
    # https: the cookie is Secure, so a real browser would only send it over HTTPS.
    async with AsyncClient(transport=ASGITransport(app=demo_app), base_url="https://test") as c:
        yield c
    demo_app.dependency_overrides.clear()


async def test_no_cookie_is_401(test_client: AsyncClient) -> None:
    response = await test_client.get("/whoami")

    assert response.status_code == 401
    assert response.json() == {"code": "not_authenticated"}


async def test_invalid_cookie_is_401(test_client: AsyncClient) -> None:
    response = await test_client.get("/whoami", headers={"Cookie": f"{SESSION_COOKIE_NAME}=nope"})

    assert response.status_code == 401
    assert response.json() == {"code": "not_authenticated"}


async def test_valid_cookie_gives_the_user(
    test_client: AsyncClient, db_session: AsyncSession, user: User
) -> None:
    created = await sessions.create_session(db_session, user.id)

    response = await test_client.get(
        "/whoami", headers={"Cookie": f"{SESSION_COOKIE_NAME}={created.token}"}
    )

    assert response.status_code == 200
    assert response.json() == {"email": "ana@example.com"}
    assert "set-cookie" not in response.headers  # fresh session: nothing to renew


async def test_extended_session_renews_the_cookie(
    test_client: AsyncClient, db_session: AsyncSession, user: User
) -> None:
    long_ago = datetime.now(UTC) - timedelta(days=2)
    created = await sessions.create_session(db_session, user.id, now=long_ago)

    response = await test_client.get(
        "/whoami", headers={"Cookie": f"{SESSION_COOKIE_NAME}={created.token}"}
    )

    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE_NAME}={created.token};")
    for attribute in ("HttpOnly", "Secure", "SameSite=strict", "Path=/", "Max-Age=5184000"):
        assert attribute in cookie
