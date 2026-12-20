"""Categories through the HTTP API (`/api/categories`). Needs local Postgres (`pnpm db:up`)."""

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.categories import DEFAULT_CATEGORY_NAMES
from tests.auth_helpers import switch_to_beto
from tests.fake_authenticator import FakeAuthenticator

URL = "/api/categories"
NO_ID = "00000000-0000-0000-0000-000000000000"


async def list_categories(client: AsyncClient) -> list[dict]:
    response = await client.get(URL)
    assert response.status_code == 200, response.text
    return response.json()["items"]


async def names(client: AsyncClient) -> list[str]:
    return [category["name"] for category in await list_categories(client)]


async def id_of(client: AsyncClient, name: str) -> str:
    # `next(...)` without a default raises StopIteration when nothing matches ≈ LINQ's First().
    return next(item["id"] for item in await list_categories(client) if item["name"] == name)


async def test_without_session_is_401(api_client: AsyncClient) -> None:
    response = await api_client.get(URL)
    assert response.status_code == 401


# --- List and create --------------------------------------------------------------------------


async def test_list_has_the_seed_in_order(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    items = await list_categories(api_client)
    assert [item["name"] for item in items] == list(DEFAULT_CATEGORY_NAMES)
    assert all(item["covered_by"] is None for item in items)


async def test_create_goes_to_the_end(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.post(URL, json={"name": "  Educación "})
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["name"] == "Educación"
    assert created["covered_by"] is None

    assert (await names(api_client))[-1] == "Educación"
    assert (await api_client.get(f"{URL}/{created['id']}")).json() == created


async def test_create_after_reorder_still_goes_to_the_end(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    ids = [item["id"] for item in await list_categories(api_client)]
    await api_client.put(f"{URL}/order", json={"ids": list(reversed(ids))})

    await api_client.post(URL, json={"name": "Educación"})
    assert (await names(api_client))[-1] == "Educación"


async def test_create_validation(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    for body, code in [
        ({"name": " "}, "string_too_short"),
        ({"name": "x" * 41}, "string_too_long"),
    ]:
        response = await api_client.post(URL, json=body)
        assert response.status_code == 422
        assert response.json()["fields"] == [{"field": "name", "code": code}]


async def test_name_taken_ignoring_case(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.post(URL, json={"name": "SALUD"})
    assert response.status_code == 409
    assert response.json() == {"code": "category_name_taken", "field": "name"}


# --- Rename -----------------------------------------------------------------------------------


async def test_rename(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    category_id = await id_of(api_client, "Otros")

    response = await api_client.patch(f"{URL}/{category_id}", json={"name": "Varios"})
    assert response.status_code == 200, response.text
    assert response.json()["name"] == "Varios"
    assert (await names(api_client))[-1] == "Varios"  # keeps its place

    response = await api_client.patch(f"{URL}/{category_id}", json={})
    assert response.json()["name"] == "Varios"


async def test_rename_to_a_taken_name(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    category_id = await id_of(api_client, "Otros")
    response = await api_client.patch(f"{URL}/{category_id}", json={"name": "salud"})
    assert response.status_code == 409
    assert response.json() == {"code": "category_name_taken", "field": "name"}


async def test_rename_rejects_null(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    category_id = await id_of(api_client, "Otros")
    response = await api_client.patch(f"{URL}/{category_id}", json={"name": None})
    assert response.status_code == 422


# --- Reorder ----------------------------------------------------------------------------------


async def test_reorder(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    ids = [item["id"] for item in await list_categories(api_client)]
    new_order = ids[1:] + ids[:1]  # "Vivienda" moves to the end

    response = await api_client.put(f"{URL}/order", json={"ids": new_order})
    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["items"]] == new_order
    assert [item["id"] for item in await list_categories(api_client)] == new_order


async def test_reorder_needs_every_category_once(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    ids = [item["id"] for item in await list_categories(api_client)]
    for wrong in [ids[1:], ids + ids[:1], ids[1:] + ids[:1] + [NO_ID], [*ids[:-1], ids[0]]]:
        response = await api_client.put(f"{URL}/order", json={"ids": wrong})
        assert response.status_code == 409, wrong
        assert response.json() == {"code": "category_order_outdated"}
    # Nothing changed.
    assert [item["id"] for item in await list_categories(api_client)] == ids


async def test_reorder_rejects_malformed_ids(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    response = await api_client.put(f"{URL}/order", json={"ids": ["not-a-uuid"]})
    assert response.status_code == 422
    assert response.json()["fields"] == [{"field": "ids.0", "code": "uuid_parsing"}]


# --- Delete -----------------------------------------------------------------------------------


async def test_delete(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    category_id = await id_of(api_client, "Mascotas")

    response = await api_client.delete(f"{URL}/{category_id}")
    assert response.status_code == 204
    assert "Mascotas" not in await names(api_client)
    assert (await api_client.get(f"{URL}/{category_id}")).status_code == 404
    assert (await api_client.patch(f"{URL}/{category_id}", json={"name": "X"})).status_code == 404

    # The name is free again, and reordering no longer expects the deleted one.
    response = await api_client.post(URL, json={"name": "Mascotas"})
    assert response.status_code == 201
    ids = [item["id"] for item in await list_categories(api_client)]
    assert (await api_client.put(f"{URL}/order", json={"ids": ids})).status_code == 200


# --- Household scope --------------------------------------------------------------------------


async def test_another_households_category_is_404(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    anas_id = await id_of(api_client, "Otros")
    await switch_to_beto(api_client, db_session)

    item = f"{URL}/{anas_id}"
    assert (await api_client.get(item)).status_code == 404
    assert (await api_client.patch(item, json={"name": "Mía"})).status_code == 404
    assert (await api_client.delete(item)).status_code == 404
    # Beto has his own seeded list, and Ana's ids don't belong in his order.
    beto_ids = [item["id"] for item in await list_categories(api_client)]
    assert anas_id not in beto_ids
    response = await api_client.put(f"{URL}/order", json={"ids": [*beto_ids[:-1], anas_id]})
    assert response.status_code == 409


async def test_unknown_id_is_404(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.get(f"{URL}/{NO_ID}")
    assert response.status_code == 404
    assert response.json() == {"code": "not_found"}
