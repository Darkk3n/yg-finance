"""Cards through the HTTP API (`/api/payment-methods`). Needs local Postgres (`pnpm db:up`)."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.auth_helpers import switch_to_beto
from tests.fake_authenticator import FakeAuthenticator

URL = "/api/payment-methods"
NO_ID = "00000000-0000-0000-0000-000000000000"


def card_body(name: str = "BBVA G", **overrides: Any) -> dict[str, Any]:
    """A valid POST body; keyword arguments replace or add fields."""
    # `{**a, **b}` merges two dicts, the right one winning (like spreading objects in JS).
    return {
        **{
            "name": name,
            "kind": "credit_card",
            "pay_half": 1,
            "statement_cut_day": 5,
            "due_day": 24,
        },
        **overrides,
    }


async def create_card(client: AsyncClient, name: str = "BBVA G", **overrides: Any) -> dict:
    response = await client.post(URL, json=card_body(name, **overrides))
    assert response.status_code == 201, response.text
    return response.json()


async def list_cards(client: AsyncClient) -> list[dict]:
    response = await client.get(URL)
    assert response.status_code == 200, response.text
    return response.json()["items"]


# --- Auth -----------------------------------------------------------------------------------


async def test_without_session_is_401(api_client: AsyncClient) -> None:
    response = await api_client.get(URL)
    assert response.status_code == 401
    assert response.json() == {"code": "not_authenticated"}


# --- Create and read ------------------------------------------------------------------------


async def test_create_card(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    created = await create_card(api_client, "  BBVA G  ")

    assert created["name"] == "BBVA G"  # trimmed
    assert created["kind"] == "credit_card"
    assert created["pay_half"] == 1
    assert created["statement_cut_day"] == 5
    assert created["due_day"] == 24
    assert created["is_active"] is True
    assert created["can_delete"] is True

    response = await api_client.get(f"{URL}/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


async def test_list_is_ordered_by_quincena_then_name(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    await create_card(api_client, "Sears", pay_half=2)
    await create_card(api_client, "banamex", pay_half=2)
    await create_card(api_client, "Palacio", pay_half=1)
    await create_card(api_client, "BBVA G", pay_half=1)

    names = [card["name"] for card in await list_cards(api_client)]
    assert names == ["BBVA G", "Palacio", "banamex", "Sears"]  # name order ignores case


@pytest.mark.parametrize(
    ("overrides", "field", "code"),
    [
        ({"name": "   "}, "name", "string_too_short"),
        ({"name": "x" * 41}, "name", "string_too_long"),
        ({"kind": "debit_card"}, "kind", "enum"),
        ({"pay_half": 3}, "pay_half", "literal_error"),
        ({"statement_cut_day": 0}, "statement_cut_day", "greater_than_equal"),
        ({"due_day": 32}, "due_day", "less_than_equal"),
        ({"is_active": False}, "is_active", "extra_forbidden"),
        (
            {"household_id": "00000000-0000-0000-0000-000000000000"},
            "household_id",
            "extra_forbidden",
        ),
    ],
)
async def test_create_validation(
    api_client: AsyncClient,
    ana: FakeAuthenticator,
    overrides: dict[str, Any],
    field: str,
    code: str,
) -> None:
    response = await api_client.post(URL, json=card_body(**overrides))
    assert response.status_code == 422
    assert response.json() == {
        "code": "validation_error",
        "fields": [{"field": field, "code": code}],
    }


async def test_create_requires_every_field(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.post(URL, json={"name": "BBVA G"})
    assert response.status_code == 422
    missing = {error["field"] for error in response.json()["fields"]}
    assert missing == {"kind", "pay_half", "statement_cut_day", "due_day"}


async def test_name_taken_ignoring_case(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    await create_card(api_client, "BBVA G")

    response = await api_client.post(URL, json=card_body("bbva g"))
    assert response.status_code == 409
    assert response.json() == {"code": "payment_method_name_taken", "field": "name"}

    # The session is still usable after the failed insert was rolled back.
    assert len(await list_cards(api_client)) == 1


# --- Update -----------------------------------------------------------------------------------


async def test_update_only_changes_sent_fields(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    created = await create_card(api_client)

    response = await api_client.patch(
        f"{URL}/{created['id']}", json={"pay_half": 2, "statement_cut_day": 20}
    )
    assert response.status_code == 200, response.text
    assert response.json() == {**created, "pay_half": 2, "statement_cut_day": 20}

    response = await api_client.patch(f"{URL}/{created['id']}", json={})
    assert response.json() == {**created, "pay_half": 2, "statement_cut_day": 20}


async def test_update_rejects_null(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    created = await create_card(api_client)
    response = await api_client.patch(f"{URL}/{created['id']}", json={"name": None})
    assert response.status_code == 422
    assert response.json()["fields"] == [{"field": "name", "code": "value_error"}]


async def test_rename_to_a_taken_name(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    await create_card(api_client, "BBVA G")
    sears = await create_card(api_client, "Sears")

    response = await api_client.patch(f"{URL}/{sears['id']}", json={"name": "BBVA g"})
    assert response.status_code == 409
    assert response.json() == {"code": "payment_method_name_taken", "field": "name"}

    # Changing only the case of its own name is fine.
    response = await api_client.patch(f"{URL}/{sears['id']}", json={"name": "SEARS"})
    assert response.status_code == 200
    assert response.json()["name"] == "SEARS"


async def test_archive_and_reactivate(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    created = await create_card(api_client)

    response = await api_client.patch(f"{URL}/{created['id']}", json={"is_active": False})
    assert response.status_code == 200
    assert response.json()["is_active"] is False
    # Archived cards stay in the list (the UI groups them under "Archivadas").
    assert [card["is_active"] for card in await list_cards(api_client)] == [False]

    response = await api_client.patch(f"{URL}/{created['id']}", json={"is_active": True})
    assert response.json()["is_active"] is True


# --- Delete -----------------------------------------------------------------------------------


async def test_delete(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    created = await create_card(api_client)

    response = await api_client.delete(f"{URL}/{created['id']}")
    assert response.status_code == 204

    assert (await api_client.get(f"{URL}/{created['id']}")).status_code == 404
    assert (await api_client.delete(f"{URL}/{created['id']}")).status_code == 404
    assert await list_cards(api_client) == []
    # The deleted card's name can be used again.
    await create_card(api_client)


# --- Household scope --------------------------------------------------------------------------


async def test_another_households_card_is_404(
    api_client: AsyncClient, db_session: AsyncSession, ana: FakeAuthenticator
) -> None:
    anas_card = await create_card(api_client, "BBVA G")
    await switch_to_beto(api_client, db_session)

    item = f"{URL}/{anas_card['id']}"
    assert (await api_client.get(item)).status_code == 404
    assert (await api_client.patch(item, json={"name": "Mía"})).status_code == 404
    assert (await api_client.delete(item)).status_code == 404
    assert await list_cards(api_client) == []
    # Names are unique per household, so Beto can use the same one.
    await create_card(api_client, "BBVA G")


async def test_unknown_id_is_404(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.get(f"{URL}/{NO_ID}")
    assert response.status_code == 404
    assert response.json() == {"code": "not_found"}
