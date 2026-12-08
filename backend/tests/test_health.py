from collections.abc import AsyncIterator

from httpx import AsyncClient
from sqlalchemy.exc import OperationalError

from app.db import get_session
from app.main import app


async def test_health_ok_when_database_is_reachable(client: AsyncClient) -> None:
    # Integration test: needs local Postgres running (`pnpm db:up`).
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


class FailingSession:
    """Stand-in for AsyncSession whose queries always fail."""

    async def execute(self, *args: object, **kwargs: object) -> None:
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))


async def override_get_session() -> AsyncIterator[FailingSession]:
    yield FailingSession()


async def test_health_returns_503_when_database_fails(client: AsyncClient) -> None:
    app.dependency_overrides[get_session] = override_get_session

    response = await client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"code": "database_unavailable"}
