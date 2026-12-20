"""Helpers for tests that go through the passkey flows over HTTP."""

from typing import Any

from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import invites
from tests.fake_authenticator import FakeAuthenticator


async def get_options(client: AsyncClient, body: dict[str, Any]) -> dict[str, Any]:
    """Step 1 of a passkey flow: the WebAuthn options for `body`'s purpose."""
    response = await client.post("/api/auth/challenges", json=body)
    assert response.status_code == 201, response.text
    return response.json()["options"]


async def register(
    client: AsyncClient, authenticator: FakeAuthenticator, token: str, name: str = "Ana"
) -> Response:
    """Accept the invite `token` with a new passkey; the client keeps the session cookie."""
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


async def switch_to_beto(api_client: AsyncClient, db_session: AsyncSession) -> None:
    """Log Ana out and register Beto, in a household of his own, on the same client."""
    await api_client.delete("/api/sessions/current")
    household = await invites.create_household(db_session, "Otra casa")
    created = await invites.create_invite(db_session, household.id, "beto@example.com")
    response = await register(api_client, FakeAuthenticator(), created.token, name="Beto")
    assert response.status_code == 201, response.text
