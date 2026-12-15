"""Mi cuenta through the HTTP API: profile, passkeys and the household.

Uses FakeAuthenticator, so WebAuthn verification is real. Needs local Postgres (`pnpm db:up`).
"""

import uuid
from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Passkey, Session, User
from app.services import invites
from tests.auth_helpers import get_options, register
from tests.fake_authenticator import FakeAuthenticator


async def add_passkey(
    client: AsyncClient, authenticator: FakeAuthenticator, label: str = "Mac"
) -> dict:
    """Add `authenticator` as one more passkey of the signed-in user; returns the new passkey."""
    options = await get_options(client, {"purpose": "register"})
    response = await client.post(
        "/api/me/passkeys",
        json={"device_label": label, "credential": authenticator.create(options)},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def list_passkeys(client: AsyncClient) -> list[dict]:
    response = await client.get("/api/me/passkeys")
    assert response.status_code == 200, response.text
    return response.json()["items"]


async def ana_household_id(db_session: AsyncSession) -> uuid.UUID:
    household_id = await db_session.scalar(
        select(User.household_id).where(User.email == "ana@example.com")
    )
    assert household_id is not None
    return household_id


async def switch_to_beto(api_client: AsyncClient, db_session: AsyncSession) -> None:
    """Log Ana out and register Beto, in a household of his own, on the same client."""
    await api_client.delete("/api/sessions/current")
    household = await invites.create_household(db_session, "Otra casa")
    created = await invites.create_invite(db_session, household.id, "beto@example.com")
    response = await register(api_client, FakeAuthenticator(), created.token, name="Beto")
    assert response.status_code == 201, response.text


# --- Profile ------------------------------------------------------------------------------


async def test_me_without_session_is_401(api_client: AsyncClient) -> None:
    response = await api_client.get("/api/me")

    assert response.status_code == 401
    assert response.json() == {"code": "not_authenticated"}


async def test_read_me(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.get("/api/me")

    assert response.status_code == 200
    body = response.json()
    assert body["display_name"] == "Ana"
    assert body["email"] == "ana@example.com"


async def test_change_my_name(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.patch("/api/me", json={"display_name": "  Ana María "})

    assert response.status_code == 200
    assert response.json()["display_name"] == "Ana María"
    assert (await api_client.get("/api/me")).json()["display_name"] == "Ana María"


async def test_patch_with_no_fields_changes_nothing(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    response = await api_client.patch("/api/me", json={})

    assert response.status_code == 200
    assert response.json()["display_name"] == "Ana"


async def test_name_cannot_be_null_or_empty(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    null = await api_client.patch("/api/me", json={"display_name": None})
    empty = await api_client.patch("/api/me", json={"display_name": "   "})

    assert null.status_code == 422
    assert null.json()["fields"] == [{"field": "display_name", "code": "value_error"}]
    assert empty.json()["fields"] == [{"field": "display_name", "code": "string_too_short"}]


async def test_email_cannot_be_changed(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.patch("/api/me", json={"email": "otra@example.com"})

    assert response.status_code == 422
    assert response.json()["fields"] == [{"field": "email", "code": "extra_forbidden"}]


# --- Listing and adding passkeys ----------------------------------------------------------


async def test_list_shows_the_passkey_of_this_session(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    items = await list_passkeys(api_client)

    assert len(items) == 1
    assert items[0]["device_label"] == "iPhone"
    assert items[0]["is_current"] is True
    assert items[0]["last_used_at"] is not None


async def test_add_a_passkey_on_this_device(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    options = await get_options(api_client, {"purpose": "register"})
    # The device that already has Ana's iPhone passkey must not create a second one.
    excluded = [item["id"] for item in options["excludeCredentials"]]
    assert len(excluded) == 1
    mac = FakeAuthenticator()

    response = await api_client.post(
        "/api/me/passkeys", json={"device_label": "Mac", "credential": mac.create(options)}
    )

    assert response.status_code == 201, response.text
    assert response.json()["device_label"] == "Mac"
    assert response.json()["is_current"] is True  # this session now runs on the Mac
    labels = {item["device_label"]: item["is_current"] for item in await list_passkeys(api_client)}
    assert labels == {"iPhone": False, "Mac": True}

    # The new passkey signs in on its own.
    await api_client.delete("/api/sessions/current")
    login_options = await get_options(api_client, {"purpose": "login"})
    login = await api_client.post("/api/sessions", json={"credential": mac.get(login_options)})
    assert login.status_code == 201, login.text


async def test_add_passkey_challenge_needs_a_session(api_client: AsyncClient) -> None:
    response = await api_client.post("/api/auth/challenges", json={"purpose": "register"})

    assert response.status_code == 401
    assert response.json() == {"code": "not_authenticated"}


async def test_an_invite_challenge_cannot_add_a_passkey(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    created = await invites.create_invite(
        db_session, await ana_household_id(db_session), "beto@example.com"
    )
    options = await get_options(api_client, {"purpose": "register", "invite_token": created.token})

    response = await api_client.post(
        "/api/me/passkeys", json={"credential": FakeAuthenticator().create(options)}
    )

    assert response.status_code == 422
    assert response.json() == {"code": "passkey_invalid"}
    assert len(await list_passkeys(api_client)) == 1


# --- Renaming and deleting passkeys -------------------------------------------------------


async def test_rename_a_passkey(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    [passkey] = await list_passkeys(api_client)

    response = await api_client.patch(
        f"/api/me/passkeys/{passkey['id']}", json={"device_label": "iPhone de Ana"}
    )

    assert response.status_code == 200
    assert response.json()["device_label"] == "iPhone de Ana"


async def test_rename_checks_the_label(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    [passkey] = await list_passkeys(api_client)

    response = await api_client.patch(
        f"/api/me/passkeys/{passkey['id']}", json={"device_label": "x" * 41}
    )

    assert response.status_code == 422
    assert response.json()["fields"] == [{"field": "device_label", "code": "string_too_long"}]


async def test_unknown_or_malformed_passkey_id(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    unknown = await api_client.delete(f"/api/me/passkeys/{uuid.uuid4()}")
    malformed = await api_client.delete("/api/me/passkeys/not-a-uuid")

    assert unknown.status_code == 404
    assert unknown.json() == {"code": "not_found"}
    assert malformed.status_code == 422
    assert malformed.json()["fields"] == [{"field": "passkey_id", "code": "uuid_parsing"}]


async def test_the_last_passkey_cannot_be_deleted(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    [passkey] = await list_passkeys(api_client)

    response = await api_client.delete(f"/api/me/passkeys/{passkey['id']}")

    assert response.status_code == 409
    assert response.json() == {"code": "last_passkey"}


async def test_delete_a_passkey(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    [iphone] = await list_passkeys(api_client)
    await add_passkey(api_client, FakeAuthenticator())

    response = await api_client.delete(f"/api/me/passkeys/{iphone['id']}")

    assert response.status_code == 204
    assert [item["device_label"] for item in await list_passkeys(api_client)] == ["Mac"]
    # The deleted passkey can no longer sign in.
    await api_client.delete("/api/sessions/current")
    options = await get_options(api_client, {"purpose": "login"})
    login = await api_client.post("/api/sessions", json={"credential": ana.get(options)})
    assert login.status_code == 422
    assert login.json() == {"code": "passkey_invalid"}


async def test_deleting_the_session_passkey_keeps_the_session(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    mac = await add_passkey(api_client, FakeAuthenticator())  # now the session's passkey

    response = await api_client.delete(f"/api/me/passkeys/{mac['id']}")

    assert response.status_code == 204
    assert (await api_client.get("/api/me")).status_code == 200
    session = await db_session.scalar(select(Session).where(Session.revoked_at.is_(None)))
    assert session is not None and session.passkey_id is None
    assert [item["is_current"] for item in await list_passkeys(api_client)] == [False]


async def test_another_users_passkey_is_not_found(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    [anas] = await list_passkeys(api_client)
    await switch_to_beto(api_client, db_session)

    renamed = await api_client.patch(f"/api/me/passkeys/{anas['id']}", json={"device_label": "x"})
    deleted = await api_client.delete(f"/api/me/passkeys/{anas['id']}")

    assert renamed.status_code == 404
    assert deleted.status_code == 404
    assert await db_session.get(Passkey, uuid.UUID(anas["id"])) is not None
    assert [item["device_label"] for item in await list_passkeys(api_client)] == ["iPhone"]


# --- Household ----------------------------------------------------------------------------


async def test_household_members_and_pending_invites(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    household_id = await ana_household_id(db_session)
    lapsed = await invites.create_invite(db_session, household_id, "beto@example.com")
    lapsed.invite.expires_at = datetime.now(UTC) - timedelta(days=1)
    resent = await invites.create_invite(db_session, household_id, "beto@example.com", days=7)
    await invites.create_invite(db_session, household_id, "carla@example.com", days=3)

    response = await api_client.get("/api/household")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Casa"
    assert [(m["display_name"], m["email"]) for m in body["members"]] == [
        ("Ana", "ana@example.com")
    ]
    # Ana's own (used) invite is gone; Beto's appears once, the re-sent one.
    pending = {item["email"]: item["expires_at"] for item in body["pending_invites"]}
    assert set(pending) == {"beto@example.com", "carla@example.com"}
    assert datetime.fromisoformat(pending["beto@example.com"]) == resent.invite.expires_at


async def test_household_shows_only_the_callers(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    await switch_to_beto(api_client, db_session)

    body = (await api_client.get("/api/household")).json()

    assert body["name"] == "Otra casa"
    assert [m["email"] for m in body["members"]] == ["beto@example.com"]
    assert body["pending_invites"] == []


async def test_household_needs_a_session(api_client: AsyncClient) -> None:
    response = await api_client.get("/api/household")

    assert response.status_code == 401
