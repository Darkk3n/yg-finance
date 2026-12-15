"""Reauth, new recovery codes and recovering access through the HTTP API.

Uses FakeAuthenticator, so WebAuthn verification is real. Needs local Postgres (`pnpm db:up`).
"""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import SESSION_COOKIE_NAME
from app.models import Passkey, RecoveryCode, Session
from tests.auth_helpers import get_options, register
from tests.fake_authenticator import FakeAuthenticator


async def new_codes(client: AsyncClient) -> list[str]:
    response = await client.post("/api/me/recovery-codes")
    assert response.status_code == 201, response.text
    return response.json()["codes"]


async def reauth(client: AsyncClient, authenticator: FakeAuthenticator) -> int:
    options = await get_options(client, {"purpose": "reauth"})
    response = await client.post(
        "/api/auth/reauth", json={"credential": authenticator.get(options)}
    )
    return response.status_code


async def make_session_check_stale(db_session: AsyncSession) -> None:
    session = await db_session.scalar(select(Session))
    assert session is not None
    session.reauthenticated_at = datetime.now(UTC) - timedelta(minutes=6)
    await db_session.flush()


@pytest.fixture
async def ana(api_client: AsyncClient, invite_token: str) -> FakeAuthenticator:
    """Ana registered with her iPhone; `api_client` holds her session."""
    authenticator = FakeAuthenticator()
    response = await register(api_client, authenticator, invite_token)
    assert response.status_code == 201, response.text
    return authenticator


# --- New recovery codes -------------------------------------------------------------------


async def test_first_codes_right_after_registering(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    codes = await new_codes(api_client)  # registering counts as the passkey check

    assert len(codes) == 10
    assert len(set(codes)) == 10
    count = await api_client.get("/api/me/recovery-codes")
    assert count.json() == {"remaining": 10}


async def test_the_check_is_used_up_by_one_set(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    await new_codes(api_client)

    response = await api_client.post("/api/me/recovery-codes")

    assert response.status_code == 403
    assert response.json() == {"code": "reauth_required"}


async def test_a_check_older_than_5_minutes_is_not_enough(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    await make_session_check_stale(db_session)

    response = await api_client.post("/api/me/recovery-codes")

    assert response.status_code == 403
    assert response.json() == {"code": "reauth_required"}


async def test_reauth_allows_a_new_set_that_replaces_the_old_one(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    old_codes = await new_codes(api_client)
    await make_session_check_stale(db_session)

    assert await reauth(api_client, ana) == 204
    codes = await new_codes(api_client)

    assert set(codes).isdisjoint(old_codes)
    total = await db_session.scalar(select(func.count()).select_from(RecoveryCode))
    assert total == 10  # the old rows were deleted


async def test_reauth_needs_a_session(api_client: AsyncClient) -> None:
    response = await api_client.post("/api/auth/challenges", json={"purpose": "reauth"})

    assert response.status_code == 401
    assert response.json() == {"code": "not_authenticated"}


async def test_reauth_rejects_a_login_challenge(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    options = await get_options(api_client, {"purpose": "login"})

    response = await api_client.post("/api/auth/reauth", json={"credential": ana.get(options)})

    assert response.status_code == 422
    assert response.json() == {"code": "passkey_invalid"}


async def test_recovery_codes_need_a_session(api_client: AsyncClient) -> None:
    response = await api_client.get("/api/me/recovery-codes")

    assert response.status_code == 401


# --- Recovering access --------------------------------------------------------------------


async def recover(
    client: AsyncClient, authenticator: FakeAuthenticator, email: str, code: str
) -> int:
    """Recovery challenge + answer; returns the final status code."""
    challenge = await client.post(
        "/api/auth/challenges",
        json={"purpose": "register", "email": email, "recovery_code": code},
    )
    if challenge.status_code != 201:
        return challenge.status_code
    response = await client.post(
        "/api/recoveries",
        json={
            "email": email,
            "recovery_code": code,
            "device_label": "Mac",
            "credential": authenticator.create(challenge.json()["options"]),
        },
    )
    return response.status_code


async def test_recover_with_a_code(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    codes = await new_codes(api_client)
    await api_client.delete("/api/sessions/current")  # every device lost
    new_device = FakeAuthenticator()
    typed_code = codes[0].upper().replace("-", " ")  # case, spaces and dashes are ignored
    challenge = await api_client.post(
        "/api/auth/challenges",
        json={"purpose": "register", "email": " Ana@Example.com ", "recovery_code": typed_code},
    )
    assert challenge.status_code == 201, challenge.text

    response = await api_client.post(
        "/api/recoveries",
        json={
            "email": "ana@example.com",
            "recovery_code": typed_code,
            "device_label": "Mac",
            "credential": new_device.create(challenge.json()["options"]),
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["email"] == "ana@example.com"
    assert response.json()["recovery_codes_remaining"] == 9
    assert SESSION_COOKIE_NAME in api_client.cookies
    passkeys = list(await db_session.scalars(select(Passkey).order_by(Passkey.created_at)))
    assert [passkey.device_label for passkey in passkeys] == ["iPhone", "Mac"]


async def test_a_code_works_only_once(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    codes = await new_codes(api_client)
    assert await recover(api_client, FakeAuthenticator(), "ana@example.com", codes[0]) == 201

    status = await recover(api_client, FakeAuthenticator(), "ana@example.com", codes[0])

    assert status == 422


@pytest.mark.parametrize(
    ("email", "code"),
    [("ana@example.com", "aaaa-aaaa"), ("nadie@example.com", None)],
)
async def test_wrong_email_or_code_is_one_error(
    api_client: AsyncClient, ana: FakeAuthenticator, email: str, code: str | None
) -> None:
    codes = await new_codes(api_client)

    response = await api_client.post(
        "/api/auth/challenges",
        json={"purpose": "register", "email": email, "recovery_code": code or codes[0]},
    )

    assert response.status_code == 422
    assert response.json() == {"code": "invalid_recovery_code"}


async def test_code_is_kept_when_the_passkey_fails(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    codes = await new_codes(api_client)
    options = await get_options(
        api_client,
        {"purpose": "register", "email": "ana@example.com", "recovery_code": codes[0]},
    )
    bad_credential = FakeAuthenticator().create(options, origin="https://evil.example.com")

    response = await api_client.post(
        "/api/recoveries",
        json={"email": "ana@example.com", "recovery_code": codes[0], "credential": bad_credential},
    )

    assert response.status_code == 422
    assert response.json() == {"code": "passkey_invalid"}
    count = await api_client.get("/api/me/recovery-codes")
    assert count.json() == {"remaining": 10}


async def test_register_challenge_needs_invite_or_email_and_code(
    api_client: AsyncClient, invite_token: str
) -> None:
    response = await api_client.post(
        "/api/auth/challenges",
        json={"purpose": "register", "invite_token": invite_token, "email": "ana@example.com"},
    )

    assert response.status_code == 422
    assert response.json() == {
        "code": "validation_error",
        # In a discriminated union, Pydantic puts the tag ("register") in the error path.
        "fields": [{"field": "register", "code": "value_error"}],
    }
