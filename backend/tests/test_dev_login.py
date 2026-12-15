"""DEV_LOGIN: sign in without a passkey, local development only (app/api/dev.py)."""

import pytest
from httpx import AsyncClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.services import dev, invites


@pytest.fixture
def dev_login_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """Turn DEV_LOGIN on for one test; monkeypatch puts the old value back afterwards."""
    monkeypatch.setattr(get_settings(), "dev_login", True)


@pytest.fixture
def dev_login_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "dev_login", False)


@pytest.fixture
async def bruno(db_session: AsyncSession) -> None:
    """A user made with `pnpm cli dev-user`: no invite, no passkey."""
    household = await invites.create_household(db_session, "Casa")
    await dev.create_user(db_session, household.id, "Bruno@Example.com", "Bruno")


@pytest.mark.usefixtures("dev_login_off", "bruno")
async def test_off_answers_like_an_unknown_url(api_client: AsyncClient) -> None:
    response = await api_client.post("/api/dev/sessions", json={"email": "bruno@example.com"})
    assert response.status_code == 404
    assert response.json() == {"code": "not_found"}
    # Not even body validation runs: a bad body can't reveal that the route exists.
    response = await api_client.post("/api/dev/sessions", json={})
    assert response.status_code == 404
    assert "set-cookie" not in response.headers


@pytest.mark.usefixtures("dev_login_on", "bruno")
async def test_on_signs_in_without_a_passkey(api_client: AsyncClient) -> None:
    response = await api_client.post("/api/dev/sessions", json={"email": " BRUNO@example.com "})
    assert response.status_code == 201
    assert response.json()["display_name"] == "Bruno"

    me = await api_client.get("/api/me")  # the cookie works like a real login's
    assert me.status_code == 200
    assert me.json()["email"] == "bruno@example.com"


@pytest.mark.usefixtures("dev_login_on")
async def test_on_unknown_email_is_not_found(api_client: AsyncClient) -> None:
    response = await api_client.post("/api/dev/sessions", json={"email": "nadie@example.com"})
    assert response.status_code == 404
    assert response.json() == {"code": "not_found"}


def test_dev_login_is_refused_outside_localhost() -> None:
    common = {"database_url": "postgresql://u:p@db/app", "auth_code_secret": "x" * 32}
    with pytest.raises(ValidationError, match="DEV_LOGIN"):
        Settings(dev_login=True, app_url="https://finanzas.example.com", **common)

    assert Settings(dev_login=True, app_url="http://localhost:5173", **common).dev_login
    assert not Settings(dev_login=False, app_url="https://finanzas.example.com", **common).dev_login
