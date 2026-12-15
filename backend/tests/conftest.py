"""Shared pytest fixtures (pytest discovers this file automatically)."""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from tests.database import use_test_database

# Before anything imports app.db: its engine must be created with the test database's URL.
use_test_database()

from app.config import get_settings  # noqa: E402
from app.db import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.services import invites  # noqa: E402
from tests.auth_helpers import register  # noqa: E402
from tests.fake_authenticator import FakeAuthenticator  # noqa: E402


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """HTTP client that calls the app in-process, no real server needed."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    # Undo any dependency overrides a test made.
    app.dependency_overrides.clear()


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """A session inside a transaction that is rolled back after the test.

    Tests can add rows and even call `commit()` (it only commits a savepoint); nothing is left
    in the local database afterwards. Needs local Postgres running (`pnpm db:up`).
    """
    # NullPool: each test gets a fresh connection on its own event loop.
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()
    await engine.dispose()


@pytest.fixture
async def api_client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """Client for the real app whose requests use the test's rolled-back `db_session`.

    https: the session cookie is Secure, so httpx (like a browser) only stores and sends it back
    over HTTPS. The client keeps cookies between requests, like a browser tab.
    """

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
async def invite_token(db_session: AsyncSession) -> str:
    """A household "Casa" and an unused invite for ana@example.com; returns the link token."""
    household = await invites.create_household(db_session, "Casa")
    created = await invites.create_invite(db_session, household.id, "ana@example.com")
    return created.token


@pytest.fixture
async def ana(api_client: AsyncClient, invite_token: str) -> FakeAuthenticator:
    """Ana registered with her iPhone; `api_client` holds her session."""
    authenticator = FakeAuthenticator()
    response = await register(api_client, authenticator, invite_token)
    assert response.status_code == 201, response.text
    return authenticator
