"""The error format of docs/API.md §7, checked on a small app built only for these tests."""

from collections.abc import AsyncIterator
from decimal import Decimal

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, ConfigDict, Field

from app.errors import ApiError, register_error_handlers

demo_app = FastAPI()
register_error_handlers(demo_app)


class ThingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(max_length=5)
    amount: Decimal = Field(gt=0)


@demo_app.post("/things")
async def create_thing(thing: ThingCreate) -> ThingCreate:
    return thing


@demo_app.get("/conflict")
async def conflict() -> None:
    raise ApiError(409, "category_name_taken", field="name", details={"name": "Súper"})


@demo_app.get("/crash")
async def crash() -> None:
    raise RuntimeError("secret internal detail")


@pytest.fixture
async def test_client() -> AsyncIterator[AsyncClient]:
    # raise_app_exceptions=False: get the 500 response instead of the exception re-raised here.
    transport = ASGITransport(app=demo_app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_api_error_uses_the_error_format(test_client: AsyncClient) -> None:
    response = await test_client.get("/conflict")

    assert response.status_code == 409
    assert response.json() == {
        "code": "category_name_taken",
        "field": "name",
        "details": {"name": "Súper"},
    }


async def test_validation_error_lists_each_field(test_client: AsyncClient) -> None:
    response = await test_client.post(
        "/things", json={"name": "too long", "amount": "0", "household_id": "x"}
    )

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    assert sorted(body["fields"], key=lambda field: field["field"]) == [
        {"field": "amount", "code": "greater_than"},
        {"field": "household_id", "code": "extra_forbidden"},
        {"field": "name", "code": "string_too_long"},
    ]


async def test_missing_field_is_reported(test_client: AsyncClient) -> None:
    response = await test_client.post("/things", json={"name": "ok"})

    assert response.json()["fields"] == [{"field": "amount", "code": "missing"}]


async def test_unexpected_error_hides_details(test_client: AsyncClient) -> None:
    response = await test_client.get("/crash")

    assert response.status_code == 500
    assert response.json() == {"code": "internal_error"}


async def test_unknown_route_is_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {"code": "not_found"}


async def test_wrong_method_keeps_the_allow_header(client: AsyncClient) -> None:
    response = await client.delete("/api/health")

    assert response.status_code == 405
    assert response.json() == {"code": "method_not_allowed"}
    assert response.headers["allow"] == "GET"
