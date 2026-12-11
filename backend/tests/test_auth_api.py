"""Invite check, passkey registration, login and logout through the HTTP API.

Uses FakeAuthenticator, so WebAuthn verification is real. Needs local Postgres (`pnpm db:up`).
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import SESSION_COOKIE_NAME
from app.models import Invite, Passkey, Session, User
from app.services import invites
from tests.fake_authenticator import FakeAuthenticator


@pytest.fixture
async def invite_token(db_session: AsyncSession) -> str:
    household = await invites.create_household(db_session, "Casa")
    created = await invites.create_invite(db_session, household.id, "ana@example.com")
    return created.token


async def get_options(client: AsyncClient, body: dict[str, Any]) -> dict[str, Any]:
    response = await client.post("/api/auth/challenges", json=body)
    assert response.status_code == 201, response.text
    return response.json()["options"]


async def register(
    client: AsyncClient, authenticator: FakeAuthenticator, token: str, name: str = "Ana"
) -> Any:
    options = await get_options(client, {"purpose": "register", "invite_token": token})
    return await client.post(
        "/api/users",
        json={
            "invite_token": token,
            "display_name": name,
            "device_label": "iPhone",
            "credential": authenticator.create(options),
        },
    )


# --- Invite check -------------------------------------------------------------------------


async def test_read_invite(api_client: AsyncClient, invite_token: str) -> None:
    response = await api_client.get(f"/api/invites/{invite_token}")

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "ana@example.com"
    assert body["household_name"] == "Casa"


async def test_unknown_invite_is_invalid(api_client: AsyncClient) -> None:
    response = await api_client.get("/api/invites/0123456789abcdef0123456789abcdef")

    assert response.status_code == 422
    assert response.json() == {"code": "invite_invalid"}


async def test_expired_invite(
    api_client: AsyncClient, db_session: AsyncSession, invite_token: str
) -> None:
    invite = await db_session.scalar(select(Invite))
    assert invite is not None
    invite.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    await db_session.flush()

    response = await api_client.get(f"/api/invites/{invite_token}")

    assert response.status_code == 410
    assert response.json() == {"code": "invite_expired"}


# --- Registration -------------------------------------------------------------------------


async def test_register_creates_user_passkey_and_session(
    api_client: AsyncClient, db_session: AsyncSession, invite_token: str
) -> None:
    authenticator = FakeAuthenticator()

    response = await register(api_client, authenticator, invite_token, name="  Ana  ")

    assert response.status_code == 201, response.text
    assert response.json()["display_name"] == "Ana"  # spaces stripped
    assert response.json()["email"] == "ana@example.com"
    assert SESSION_COOKIE_NAME in api_client.cookies

    user = await db_session.scalar(select(User))
    passkey = await db_session.scalar(select(Passkey))
    invite = await db_session.scalar(select(Invite))
    assert user is not None and passkey is not None and invite is not None
    assert passkey.user_id == user.id
    assert passkey.credential_id == authenticator.credential_id
    assert passkey.device_label == "iPhone"
    assert invite.used_by_user_id == user.id


async def test_invite_works_only_once(api_client: AsyncClient, invite_token: str) -> None:
    await register(api_client, FakeAuthenticator(), invite_token)

    response = await api_client.post(
        "/api/auth/challenges", json={"purpose": "register", "invite_token": invite_token}
    )

    assert response.status_code == 409
    assert response.json() == {"code": "invite_used"}


async def test_answer_cannot_be_replayed(api_client: AsyncClient, invite_token: str) -> None:
    authenticator = FakeAuthenticator()
    options = await get_options(api_client, {"purpose": "register", "invite_token": invite_token})
    body = {
        "invite_token": invite_token,
        "display_name": "Ana",
        "credential": authenticator.create(options),
    }
    # First attempt fails on purpose (name too long is caught before the challenge is used)...
    first = await api_client.post("/api/users", json={**body, "display_name": "x" * 31})
    assert first.status_code == 422
    assert first.json()["fields"] == [{"field": "display_name", "code": "string_too_long"}]
    # ...then the same answer is accepted once, and never again.
    assert (await api_client.post("/api/users", json=body)).status_code == 201

    replay = await api_client.post("/api/users", json=body)

    assert replay.status_code == 422
    assert replay.json() == {"code": "passkey_invalid"}


async def test_answer_from_another_site_is_rejected(
    api_client: AsyncClient, invite_token: str
) -> None:
    options = await get_options(api_client, {"purpose": "register", "invite_token": invite_token})
    credential = FakeAuthenticator().create(options, origin="https://evil.example.com")

    response = await api_client.post(
        "/api/users",
        json={"invite_token": invite_token, "display_name": "Ana", "credential": credential},
    )

    assert response.status_code == 422
    assert response.json() == {"code": "passkey_invalid"}


async def test_client_cannot_send_household_id(api_client: AsyncClient, invite_token: str) -> None:
    response = await api_client.post(
        "/api/users",
        json={
            "invite_token": invite_token,
            "display_name": "Ana",
            "credential": {},
            "household_id": "00000000-0000-0000-0000-000000000000",
        },
    )

    assert response.status_code == 422
    assert {"field": "household_id", "code": "extra_forbidden"} in response.json()["fields"]


# --- Login and logout ---------------------------------------------------------------------


async def test_log_out_then_log_in(
    api_client: AsyncClient, db_session: AsyncSession, invite_token: str
) -> None:
    authenticator = FakeAuthenticator()
    await register(api_client, authenticator, invite_token)

    logout = await api_client.delete("/api/sessions/current")

    assert logout.status_code == 204
    assert SESSION_COOKIE_NAME not in api_client.cookies
    first_session = await db_session.scalar(select(Session))
    assert first_session is not None and first_session.revoked_at is not None

    options = await get_options(api_client, {"purpose": "login"})
    login = await api_client.post("/api/sessions", json={"credential": authenticator.get(options)})

    assert login.status_code == 201, login.text
    assert login.json()["email"] == "ana@example.com"
    assert SESSION_COOKIE_NAME in api_client.cookies
    passkey = await db_session.scalar(select(Passkey))
    assert passkey is not None and passkey.sign_count == 1


async def test_login_with_unknown_passkey_fails(api_client: AsyncClient) -> None:
    authenticator = FakeAuthenticator()  # never registered
    options = await get_options(api_client, {"purpose": "login"})

    response = await api_client.post(
        "/api/sessions", json={"credential": authenticator.get(options)}
    )

    assert response.status_code == 422
    assert response.json() == {"code": "passkey_invalid"}


async def test_log_out_without_session_is_401(api_client: AsyncClient) -> None:
    response = await api_client.delete("/api/sessions/current")

    assert response.status_code == 401
    assert response.json() == {"code": "not_authenticated"}


async def test_unknown_purpose_is_a_validation_error(api_client: AsyncClient) -> None:
    response = await api_client.post("/api/auth/challenges", json={"purpose": "hack"})

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
