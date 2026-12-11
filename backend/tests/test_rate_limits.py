"""Rate limits on the auth endpoints. Needs local Postgres (`pnpm db:up`)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import Request
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import client_ip
from app.config import get_settings
from app.errors import ApiError
from app.services import rate_limits
from app.services.rate_limits import MAX_ATTEMPTS, WINDOW, AuthAction


async def fill_up(db_session: AsyncSession, ip: str, at: datetime | None = None) -> None:
    for _ in range(MAX_ATTEMPTS):
        await rate_limits.check_and_record(db_session, AuthAction.LOGIN, ip, now=at)


async def test_blocks_after_the_limit(db_session: AsyncSession) -> None:
    await fill_up(db_session, "1.2.3.4")

    with pytest.raises(ApiError) as caught:
        await rate_limits.check_and_record(db_session, AuthAction.LOGIN, "1.2.3.4")

    assert caught.value.status_code == 429
    assert caught.value.code == "rate_limited"


async def test_limit_is_per_ip_and_action(db_session: AsyncSession) -> None:
    await fill_up(db_session, "1.2.3.4")

    # Neither raises: another IP, or the same IP on another action.
    await rate_limits.check_and_record(db_session, AuthAction.LOGIN, "5.6.7.8")
    await rate_limits.check_and_record(db_session, AuthAction.REGISTER, "1.2.3.4")


async def test_allowed_again_after_the_window(db_session: AsyncSession) -> None:
    long_ago = datetime.now(UTC) - WINDOW - timedelta(minutes=1)
    await fill_up(db_session, "1.2.3.4", at=long_ago)

    await rate_limits.check_and_record(db_session, AuthAction.LOGIN, "1.2.3.4")  # no raise


async def test_login_endpoint_answers_429(api_client: AsyncClient) -> None:
    for _ in range(MAX_ATTEMPTS):
        response = await api_client.post("/api/auth/challenges", json={"purpose": "login"})
        assert response.status_code == 201

    response = await api_client.post("/api/auth/challenges", json={"purpose": "login"})

    assert response.status_code == 429
    assert response.json() == {"code": "rate_limited"}


def make_request(forwarded_for: str | None) -> Request:
    headers = [(b"x-forwarded-for", forwarded_for.encode())] if forwarded_for else []
    return Request({"type": "http", "headers": headers, "client": ("10.0.0.1", 1234)})


def test_client_ip_ignores_forwarded_header_by_default() -> None:
    assert client_ip(make_request("1.2.3.4")) == "10.0.0.1"


def test_client_ip_uses_forwarded_header_behind_a_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    # monkeypatch undoes the change after the test (≈ a scoped override of a setting).
    monkeypatch.setattr(get_settings(), "trust_proxy_headers", True)

    assert client_ip(make_request("1.2.3.4, 76.76.21.1")) == "1.2.3.4"
