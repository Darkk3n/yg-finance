"""Recurring expenses through the HTTP API (`/api/recurring-expenses`). Needs local Postgres
(`pnpm db:up`). The rules shared with incomes are covered in more depth in test_incomes_api.py."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from tests.auth_helpers import switch_to_beto
from tests.fake_authenticator import FakeAuthenticator

URL = "/api/recurring-expenses"
CARDS = "/api/payment-methods"
CATEGORIES = "/api/categories"
NO_ID = "00000000-0000-0000-0000-000000000000"


async def create(client: AsyncClient, **overrides: Any) -> dict:
    response = await post(client, **overrides)
    assert response.status_code == 201, response.text
    return response.json()


async def post(client: AsyncClient, **overrides: Any) -> Response:
    """POST a cash item paid every quincena and shared by both; keyword arguments change it."""
    body = {
        "name": "Luz",
        "amount": "150.00",
        "responsible_user_id": None,
        "recurrence": "every_pay_period",
        "start_month": "2026-01",
        **overrides,
    }
    return await client.post(URL, json=body)


async def patch(client: AsyncClient, item: dict, **changes: Any) -> Response:
    return await client.patch(f"{URL}/{item['id']}", json=changes)


async def change_amount(client: AsyncClient, item: dict, amount: str, month: str) -> dict:
    response = await client.post(
        f"{URL}/{item['id']}/amount-changes", json={"amount": amount, "effective_month": month}
    )
    assert response.status_code == 201, response.text
    return response.json()


async def list_items(client: AsyncClient) -> list[dict]:
    response = await client.get(URL)
    assert response.status_code == 200, response.text
    return response.json()["items"]


async def create_card(client: AsyncClient, name: str = "BBVA G", pay_half: int = 1) -> dict:
    body = {
        "name": name,
        "kind": "credit_card",
        "pay_half": pay_half,
        "statement_cut_day": 5,
        "due_day": 24,
    }
    response = await client.post(CARDS, json=body)
    assert response.status_code == 201, response.text
    return response.json()


async def archive(client: AsyncClient, card: dict) -> Response:
    return await client.patch(f"{CARDS}/{card['id']}", json={"is_active": False})


async def category(client: AsyncClient, name: str = "Supermercado") -> dict:
    items = (await client.get(CATEGORIES)).json()["items"]
    return next(item for item in items if item["name"] == name)


def assert_field_error(response: Response, field: str, code: str) -> None:
    assert response.status_code == 422, response.text
    assert response.json() == {
        "code": "validation_error",
        "fields": [{"field": field, "code": code}],
    }


async def test_without_session_is_401(api_client: AsyncClient) -> None:
    assert (await api_client.get(URL)).status_code == 401


# --- Create and read ------------------------------------------------------------------------


async def test_create_cash_item(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    home = await category(api_client, "Vivienda")
    me = (await api_client.get("/api/me")).json()["id"]
    created = await create(
        api_client, name=" Luz ", amount="150", category_id=home["id"], responsible_user_id=me
    )

    assert created == {
        "id": created["id"],
        "name": "Luz",
        "amount": "150.00",
        "responsible_user_id": me,
        "category_id": home["id"],
        "category_name": "Vivienda",
        "payment_method_id": None,
        "recurrence": "every_pay_period",
        "pay_half": None,
        "start_month": "2026-01",
        "end_month": None,
        "covers_category_id": None,
        "covers_category_name": None,
        "notes": None,
        "replaces_id": None,
        "is_ended": False,
    }
    assert (await api_client.get(f"{URL}/{created['id']}")).json() == created


async def test_responsible_person_must_be_sent(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    """null means "Ambos", so leaving it out is an error rather than a silent "Ambos"."""
    response = await api_client.post(
        URL,
        json={
            "name": "Luz",
            "amount": "1",
            "recurrence": "every_pay_period",
            "start_month": "2026-01",
        },
    )
    assert_field_error(response, "responsible_user_id", "missing")


async def test_list_by_name_with_ended_ones_marked(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    await create(api_client, name="Luz")
    await create(api_client, name="agua", start_month="2020-01", end_month="2020-06")
    items = await list_items(api_client)
    assert [(item["name"], item["is_ended"]) for item in items] == [("agua", True), ("Luz", False)]


async def test_cash_monthly_needs_a_quincena(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    assert_field_error(await post(api_client, recurrence="monthly"), "pay_half", "missing")


@pytest.mark.parametrize(
    "field", ["responsible_user_id", "category_id", "payment_method_id", "covers_category_id"]
)
async def test_unknown_references_are_422(
    api_client: AsyncClient, ana: FakeAuthenticator, field: str
) -> None:
    monthly = {"recurrence": "monthly", "pay_half": 1}
    response = await post(api_client, **monthly, **{field: NO_ID})
    assert_field_error(response, field, "not_in_household")

    item = await create(api_client, **monthly)
    assert_field_error(await patch(api_client, item, **{field: NO_ID}), field, "not_in_household")


# --- Card rules -----------------------------------------------------------------------------


async def test_card_item_takes_the_cards_quincena(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    bbva = await create_card(api_client, pay_half=2)
    created = await create(
        api_client, payment_method_id=bbva["id"], recurrence="monthly", pay_half=1
    )
    assert created["pay_half"] == 2  # the one sent is ignored

    response = await patch(api_client, created, pay_half=1)
    assert response.json()["pay_half"] == 2

    # Choosing another card copies that card's quincena.
    palacio = await create_card(api_client, "Palacio", pay_half=1)
    response = await patch(api_client, created, payment_method_id=palacio["id"])
    assert response.json()["pay_half"] == 1

    # Back to cash: the quincena can be chosen again.
    response = await patch(api_client, created, payment_method_id=None, pay_half=2)
    assert response.json()["payment_method_id"] is None
    assert response.json()["pay_half"] == 2


async def test_card_cant_charge_every_quincena(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    card = await create_card(api_client)
    response = await post(api_client, payment_method_id=card["id"])
    assert_field_error(response, "recurrence", "not_allowed_with_card")

    # The same when a PATCH only adds the card, or only changes the frequency.
    cash = await create(api_client)
    response = await patch(api_client, cash, payment_method_id=card["id"])
    assert_field_error(response, "recurrence", "not_allowed_with_card")

    on_card = await create(api_client, payment_method_id=card["id"], recurrence="monthly")
    response = await patch(api_client, on_card, recurrence="every_pay_period")
    assert_field_error(response, "recurrence", "not_allowed_with_card")


async def test_every_quincena_cash_item_moves_to_a_card_as_monthly(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    card = await create_card(api_client, pay_half=2)
    item = await create(api_client)
    response = await patch(api_client, item, payment_method_id=card["id"], recurrence="monthly")
    assert response.status_code == 200, response.text
    assert response.json()["pay_half"] == 2


async def test_archived_card_cant_be_used(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    card = await create_card(api_client)
    ended = await create(
        api_client,
        payment_method_id=card["id"],
        recurrence="monthly",
        start_month="2020-01",
        end_month="2020-06",
    )
    assert (await archive(api_client, card)).status_code == 200

    response = await post(api_client, payment_method_id=card["id"], recurrence="monthly")
    assert_field_error(response, "payment_method_id", "archived")

    # An ended item stays on it and can be renamed, but not made active again.
    assert (await patch(api_client, ended, name="Fox")).status_code == 200
    response = await patch(api_client, ended, end_month=None)
    assert_field_error(response, "payment_method_id", "archived")


# --- Set-aside funds ------------------------------------------------------------------------


async def test_fund_covers_a_category(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    groceries = await category(api_client)
    fund = await create(api_client, name="Comida y Despensa", covers_category_id=groceries["id"])
    assert fund["covers_category_name"] == "Supermercado"
    assert (await category(api_client))["covered_by"] == "Comida y Despensa"

    # Deleting the category is blocked while the fund is active...
    response = await api_client.delete(f"{CATEGORIES}/{groceries['id']}")
    assert response.status_code == 409
    assert response.json() == {
        "code": "category_in_use",
        "details": {"funds": ["Comida y Despensa"], "budgets": 0},
    }

    # ... and allowed once it ended. The ended fund still shows the name and can be edited.
    assert (await patch(api_client, fund, end_month="2026-02")).json()["is_ended"] is True
    assert (await category(api_client))["covered_by"] is None
    assert (await api_client.delete(f"{CATEGORIES}/{groceries['id']}")).status_code == 204
    response = await patch(api_client, fund, name="Despensa")
    assert response.json()["covers_category_name"] == "Supermercado"

    # It can't become active again covering a category that no longer exists.
    response = await patch(api_client, fund, end_month=None)
    assert_field_error(response, "covers_category_id", "not_in_household")


async def test_a_fund_is_always_cash(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    card = await create_card(api_client)
    groceries = await category(api_client)
    on_card = {"payment_method_id": card["id"], "recurrence": "monthly"}

    response = await post(api_client, **on_card, covers_category_id=groceries["id"])
    assert_field_error(response, "covers_category_id", "not_allowed_with_card")

    # Moving a fund to a card turns the fund off.
    fund = await create(api_client, covers_category_id=groceries["id"])
    response = await patch(api_client, fund, **on_card)
    assert response.status_code == 200, response.text
    assert response.json()["covers_category_id"] is None

    response = await patch(api_client, fund, covers_category_id=groceries["id"])
    assert_field_error(response, "covers_category_id", "not_allowed_with_card")


async def test_deleted_category_keeps_showing(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    pets = await category(api_client, "Mascotas")
    item = await create(api_client, category_id=pets["id"])
    assert (await api_client.delete(f"{CATEGORIES}/{pets['id']}")).status_code == 204

    response = await patch(api_client, item, name="Croquetas", category_id=pets["id"])
    assert response.status_code == 200, response.text
    assert response.json()["category_name"] == "Mascotas"

    # A new item can't pick it.
    response = await post(api_client, category_id=pets["id"])
    assert_field_error(response, "category_id", "not_in_household")


# --- Cards in use ---------------------------------------------------------------------------


async def test_card_in_use_cant_be_archived_or_deleted(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    card = await create_card(api_client)
    on_card = {"payment_method_id": card["id"]}
    insurance = await create(api_client, name="Seguro", recurrence="monthly", **on_card)
    await create(
        api_client, name="Anualidad", recurrence="one_time", start_month="2099-01", **on_card
    )
    # A change for a future month leaves two rows of the same item: it is listed once.
    insurance = await change_amount(api_client, insurance, "200", "2099-01")

    response = await archive(api_client, card)
    assert response.status_code == 409
    assert response.json() == {
        "code": "payment_method_in_use",
        "details": {"items": ["Anualidad (una vez)", "Seguro (mensual)"]},
    }
    response = await api_client.get(f"{CARDS}/{card['id']}")
    assert response.json()["can_delete"] is False
    response = await api_client.delete(f"{CARDS}/{card['id']}")
    assert response.status_code == 409
    assert response.json() == {"code": "payment_method_has_history"}


async def test_card_with_only_ended_items_can_be_archived_but_not_deleted(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    card = await create_card(api_client)
    item = await create(
        api_client,
        payment_method_id=card["id"],
        recurrence="one_time",
        start_month="2020-01",
    )
    response = await archive(api_client, card)
    assert response.status_code == 200
    assert response.json()["can_delete"] is False

    # An item entered by mistake and deleted doesn't count.
    assert (await api_client.delete(f"{URL}/{item['id']}")).status_code == 204
    assert (await api_client.delete(f"{CARDS}/{card['id']}")).status_code == 204


# --- Amount changes, history and delete -----------------------------------------------------


async def test_amount_change_copies_everything_else(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    me = (await api_client.get("/api/me")).json()["id"]
    card = await create_card(api_client, pay_half=2)
    on_card = await create(
        api_client,
        payment_method_id=card["id"],
        recurrence="monthly",
        responsible_user_id=me,
        category_id=(await category(api_client, "Suscripciones"))["id"],
        end_month="2099-12",
        notes="Plan familiar",
    )
    fund = await create(api_client, covers_category_id=(await category(api_client))["id"])

    for old in [on_card, fund]:
        new = await change_amount(api_client, old, "319", "2026-03")
        assert new == {
            **old,
            "id": new["id"],
            "amount": "319.00",
            "start_month": "2026-03",
            "replaces_id": old["id"],
        }
        history = (await api_client.get(f"{URL}/{new['id']}/history")).json()["items"]
        assert [(row["id"], row["amount"], row["end_month"]) for row in history] == [
            (old["id"], "150.00", "2026-02")
        ]
    assert len(await list_items(api_client)) == 2


async def test_replaced_rows_are_read_only(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    old = await create(api_client)
    await change_amount(api_client, old, "1", "2026-03")
    item = f"{URL}/{old['id']}"
    for response in [
        await patch(api_client, old, name="Otro"),
        await api_client.delete(item),
        await api_client.post(
            f"{item}/amount-changes", json={"amount": "2", "effective_month": "2026-02"}
        ),
    ]:
        assert response.status_code == 409
        assert response.json() == {"code": "recurring_expense_superseded"}


async def test_delete_removes_the_item_with_its_history(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    old = await create(api_client)
    new = await change_amount(api_client, old, "1", "2026-03")
    assert (await api_client.delete(f"{URL}/{new['id']}")).status_code == 204
    for row in [old, new]:
        assert (await api_client.get(f"{URL}/{row['id']}")).status_code == 404
    assert await list_items(api_client) == []


# --- Household scope ------------------------------------------------------------------------


async def test_the_partner_can_be_responsible(
    api_client: AsyncClient, ana: FakeAuthenticator, db_session: AsyncSession
) -> None:
    me = await db_session.get_one(User, uuid.UUID((await api_client.get("/api/me")).json()["id"]))
    partner = User(household_id=me.household_id, display_name="Luis", email="luis@example.com")
    db_session.add(partner)
    await db_session.flush()
    created = await create(api_client, responsible_user_id=str(partner.id))
    assert created["responsible_user_id"] == str(partner.id)


async def test_another_household_is_out_of_reach(
    api_client: AsyncClient, ana: FakeAuthenticator, db_session: AsyncSession
) -> None:
    item = await create(api_client)
    anas_ids = {
        "responsible_user_id": (await api_client.get("/api/me")).json()["id"],
        "category_id": (await category(api_client))["id"],
        "covers_category_id": (await category(api_client))["id"],
        "payment_method_id": (await create_card(api_client))["id"],
    }
    await switch_to_beto(api_client, db_session)

    url = f"{URL}/{item['id']}"
    assert (await api_client.get(url)).status_code == 404
    assert (await patch(api_client, item, name="Mío")).status_code == 404
    assert (await api_client.delete(url)).status_code == 404
    assert (await api_client.get(f"{url}/history")).status_code == 404
    response = await api_client.post(
        f"{url}/amount-changes", json={"amount": "1", "effective_month": "2026-03"}
    )
    assert response.status_code == 404
    assert await list_items(api_client) == []

    # Nor can Beto point his own items at Ana's data.
    for field, value in anas_ids.items():
        response = await post(api_client, recurrence="monthly", pay_half=1, **{field: value})
        assert_field_error(response, field, "not_in_household")
