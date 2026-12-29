"""Installment plans through the HTTP API (`/api/installment-plans`). Needs local Postgres
(`pnpm db:up`). The balance math is covered in more depth in test_installments.py."""

from datetime import date
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app import periods
from tests.auth_helpers import switch_to_beto
from tests.fake_authenticator import FakeAuthenticator

URL = "/api/installment-plans"
CARDS = "/api/payment-methods"
CATEGORIES = "/api/categories"
NO_ID = "00000000-0000-0000-0000-000000000000"


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here runs on 6 December 2026. `autouse`: applied without asking for it."""
    set_today(monkeypatch, date(2026, 12, 6))


def set_today(monkeypatch: pytest.MonkeyPatch, day: date) -> None:
    # monkeypatch swaps a function for the length of the test and then puts it back.
    monkeypatch.setattr(periods, "today", lambda timezone: day)


async def create_card(client: AsyncClient, name: str = "Banamex", pay_half: int = 1) -> dict:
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


async def post(client: AsyncClient, card: dict, **overrides: Any) -> Response:
    """POST the Mac of DATA_MODEL §6.4, shared by both; keyword arguments change it."""
    body = {
        "name": "Mac",
        "responsible_user_id": None,
        "payment_method_id": card["id"],
        "total_amount": "24999.00",
        "installment_count": 18,
        "installment_amount": "1388.83",
        "first_charge_month": "2026-10",
        **overrides,
    }
    return await client.post(URL, json=body)


async def create(client: AsyncClient, card: dict, **overrides: Any) -> dict:
    response = await post(client, card, **overrides)
    assert response.status_code == 201, response.text
    return response.json()


async def read(client: AsyncClient, plan: dict) -> dict:
    response = await client.get(f"{URL}/{plan['id']}")
    assert response.status_code == 200, response.text
    return response.json()


async def patch(client: AsyncClient, plan: dict, **changes: Any) -> Response:
    return await client.patch(f"{URL}/{plan['id']}", json=changes)


async def pay_off(
    client: AsyncClient, plan: dict, month: str, amount: str = "22221.28"
) -> Response:
    return await client.put(f"{URL}/{plan['id']}/payoff", json={"month": month, "amount": amount})


async def category(client: AsyncClient, name: str = "Tecnología") -> dict:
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


# --- Create, read and list --------------------------------------------------------------------


async def test_create(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    card = await create_card(api_client)
    tech = await category(api_client)
    me = (await api_client.get("/api/me")).json()["id"]
    created = await create(
        api_client, card, name=" Mac ", category_id=tech["id"], responsible_user_id=me
    )

    assert created == {
        "id": created["id"],
        "name": "Mac",
        "responsible_user_id": me,
        "payment_method_id": card["id"],
        "category_id": tech["id"],
        "category_name": "Tecnología",
        "total_amount": "24999.00",
        "installment_count": 18,
        "installment_amount": "1388.83",
        "first_charge_month": "2026-10",
        "paid_off_month": None,
        "payoff_amount": None,
        "notes": None,
        "created_at": created["created_at"],
        "created_by_user_id": me,
        "last_month": "2028-03",
        "charges_done": 2,
        "remaining_count": 16,
        "remaining_amount": "22221.28",
        "next_charge_month": "2026-12",
        "is_ended": False,
    }
    assert created["created_at"].endswith("Z")
    assert await read(api_client, created) == created


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("installment_count", 0, "greater_than_equal"),
        ("installment_count", 121, "less_than_equal"),
        ("installment_amount", "0", "greater_than"),
        ("total_amount", "10.999", "decimal_max_places"),
        ("first_charge_month", "1999-12", "greater_than_equal"),
        ("first_charge_month", "2101-01", "less_than_equal"),
        ("payment_method_id", None, "uuid_type"),
        ("payment_method_id", NO_ID, "not_in_household"),
        ("category_id", NO_ID, "not_in_household"),
        ("responsible_user_id", NO_ID, "not_in_household"),
        ("paid_off_month", "2026-12", "extra_forbidden"),  # only through /payoff
    ],
)
async def test_create_validation(
    api_client: AsyncClient, ana: FakeAuthenticator, field: str, value: Any, code: str
) -> None:
    card = await create_card(api_client)
    assert_field_error(await post(api_client, card, **{field: value}), field, code)


async def test_list_order_and_summary(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    late = await create_card(api_client, "Amex", pay_half=2)
    early = await create_card(api_client, "Liverpool", pay_half=1)
    empty = {"remaining_amount": "0.00", "monthly_amount": "0.00", "active_count": 0}
    response = await api_client.get(URL)
    assert response.json() == {"items": [], "summary": {**empty, "monthly_by_card": []}}

    small = {"installment_count": 3, "installment_amount": "100.00", "total_amount": "300.00"}
    await create(api_client, late, name="Mac")
    await create(api_client, early, name="sala", **small, first_charge_month="2026-12")
    await create(api_client, early, name="Lentes", **small, first_charge_month="2027-01")
    await create(api_client, early, name="Viejo", **small, first_charge_month="2020-01")
    payoff = await create(api_client, early, name="Tele", **small, first_charge_month="2026-12")
    await pay_off(api_client, payoff, "2026-12", "290.00")

    body = (await api_client.get(URL)).json()
    assert [(item["name"], item["is_ended"]) for item in body["items"]] == [
        ("Lentes", False),  # the card paid on the 15th first, then by name ignoring case
        ("sala", False),
        ("Tele", False),  # paid off, but its payoff isn't paid until the 15th
        ("Viejo", True),
        ("Mac", False),
    ]
    assert body["summary"] == {
        "remaining_amount": "22821.28",  # 300 + 300 + 22,221.28
        "monthly_amount": "1488.83",  # sala and Mac: Lentes hasn't started, Tele charges a payoff
        "active_count": 4,
        "monthly_by_card": [
            {"payment_method_id": early["id"], "monthly_amount": "100.00"},
            {"payment_method_id": late["id"], "monthly_amount": "1388.83"},
        ],
    }


# --- Edit ---------------------------------------------------------------------------------------


async def test_edit_in_place(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    card = await create_card(api_client)
    plan = await create(api_client, card, notes="x")
    response = await patch(
        api_client, plan, installment_count=12, installment_amount="2083.25", notes=None
    )
    assert response.status_code == 200, response.text
    edited = response.json()
    assert edited["id"] == plan["id"]
    assert edited["last_month"] == "2027-09"
    assert edited["remaining_amount"] == "20832.50"
    assert edited["notes"] is None
    assert edited["name"] == "Mac"
    assert (await patch(api_client, plan)).json() == edited
    assert_field_error(
        await patch(api_client, plan, total_amount=None), "total_amount", "value_error"
    )


async def test_moving_to_another_card_follows_its_quincena(
    api_client: AsyncClient, ana: FakeAuthenticator, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_today(monkeypatch, date(2026, 12, 20))
    plan = await create(api_client, await create_card(api_client, "A", pay_half=1))
    assert plan["charges_done"] == 3
    late = await create_card(api_client, "B", pay_half=2)
    moved = (await patch(api_client, plan, payment_method_id=late["id"])).json()
    assert moved["charges_done"] == 2


# --- Payoff -------------------------------------------------------------------------------------


async def test_pay_off_and_undo(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    plan = await create(api_client, await create_card(api_client))
    response = await pay_off(api_client, plan, "2026-12")
    assert response.status_code == 200, response.text
    assert response.json() == {
        **plan,
        "paid_off_month": "2026-12",
        "payoff_amount": "22221.28",
        "remaining_count": 0,
        "remaining_amount": "0.00",
        "next_charge_month": None,
    }
    # PUT again replaces it.
    again = (await pay_off(api_client, plan, "2027-01", "20000")).json()
    assert (again["paid_off_month"], again["payoff_amount"]) == ("2027-01", "20000.00")

    # Undo gives back exactly the plan from before; a second undo changes nothing.
    for _ in range(2):
        response = await api_client.delete(f"{URL}/{plan['id']}/payoff")
        assert response.status_code == 204
        assert await read(api_client, plan) == plan


async def test_payoff_month_is_one_of_the_plans(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    plan = await create(api_client, await create_card(api_client))
    for month in ("2026-09", "2028-04"):
        assert_field_error(await pay_off(api_client, plan, month), "month", "out_of_range")
    for month in ("2026-10", "2028-03"):
        assert (await pay_off(api_client, plan, month)).status_code == 200
    assert_field_error(await pay_off(api_client, plan, "2026-12", "0"), "amount", "greater_than")


async def test_edits_keep_the_payoff_inside_the_plan(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    plan = await create(api_client, await create_card(api_client))
    await pay_off(api_client, plan, "2027-03")  # its 6th month
    code = "payoff_outside_plan"
    response = await patch(api_client, plan, installment_count=5)
    assert_field_error(response, "installment_count", code)
    response = await patch(api_client, plan, first_charge_month="2027-04")
    assert_field_error(response, "first_charge_month", code)
    response = await patch(api_client, plan, first_charge_month="2025-01")
    assert_field_error(response, "first_charge_month", code)
    assert (await patch(api_client, plan, installment_count=6)).status_code == 200


# --- Delete ------------------------------------------------------------------------------------


async def test_delete_running_finished_or_paid_off(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    card = await create_card(api_client)
    running = await create(api_client, card)
    finished = await create(api_client, card, installment_count=2)
    assert finished["is_ended"]
    paid_off = await create(api_client, card)
    assert (await pay_off(api_client, paid_off, "2026-12")).status_code == 200

    for plan in (running, finished, paid_off):
        url = f"{URL}/{plan['id']}"
        assert (await api_client.delete(url)).status_code == 204
        assert (await api_client.get(url)).status_code == 404
    body = (await api_client.get(URL)).json()
    assert body["items"] == []
    assert body["summary"]["remaining_amount"] == "0.00"


# --- Cards in use --------------------------------------------------------------------------------


async def test_card_with_a_running_plan_cant_be_archived_or_deleted(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    card = await create_card(api_client)
    plan = await create(api_client, card)
    response = await api_client.post(
        "/api/recurring-expenses",
        json={
            "name": "Seguro",
            "amount": "1",
            "responsible_user_id": None,
            "recurrence": "monthly",
            "start_month": "2026-01",
            "payment_method_id": card["id"],
        },
    )
    assert response.status_code == 201, response.text
    insurance_id = response.json()["id"]
    response = await archive(api_client, card)
    assert response.status_code == 409
    assert response.json() == {
        "code": "payment_method_in_use",
        "details": {"items": ["Seguro (mensual)", "Mac (2 de 18)"]},
    }

    await api_client.delete(f"/api/recurring-expenses/{insurance_id}")
    assert (await api_client.get(f"{CARDS}/{card['id']}")).json()["can_delete"] is False
    assert (await api_client.delete(f"{CARDS}/{card['id']}")).status_code == 409
    # A plan entered by mistake and deleted doesn't count.
    await api_client.delete(f"{URL}/{plan['id']}")
    assert (await api_client.delete(f"{CARDS}/{card['id']}")).status_code == 204


async def test_plans_on_an_archived_card(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    card = await create_card(api_client)
    plan = await create(api_client, card)
    await pay_off(api_client, plan, "2026-11")  # already paid: nothing left to charge
    assert (await archive(api_client, card)).status_code == 200

    # The finished plan can still be renamed, but nothing may charge the card again.
    assert (await patch(api_client, plan, name="Mac vieja")).status_code == 200
    archived = {"code": "payment_method_archived"}
    undo = await api_client.delete(f"{URL}/{plan['id']}/payoff")
    assert (undo.status_code, undo.json()) == (409, archived)
    later = await pay_off(api_client, plan, "2027-01")
    assert (later.status_code, later.json()) == (409, archived)
    assert_field_error(await post(api_client, card), "payment_method_id", "archived")

    # A finished plan can't be stretched back to life either.
    other = await create_card(api_client, "Otra")
    done = await create(api_client, other, installment_count=2)
    assert done["is_ended"]
    assert (await archive(api_client, other)).status_code == 200
    response = await patch(api_client, done, installment_count=12)
    assert_field_error(response, "payment_method_id", "archived")


async def test_deleted_category_keeps_showing(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    tech = await category(api_client)
    plan = await create(api_client, await create_card(api_client), category_id=tech["id"])
    assert (await api_client.delete(f"{CATEGORIES}/{tech['id']}")).status_code == 204
    assert (await read(api_client, plan))["category_name"] == "Tecnología"
    assert (await patch(api_client, plan, name="Mac 2")).status_code == 200


# --- Other households ----------------------------------------------------------------------------


async def test_another_household_is_out_of_reach(
    api_client: AsyncClient, ana: FakeAuthenticator, db_session: AsyncSession
) -> None:
    anas_card = await create_card(api_client)
    plan = await create(api_client, anas_card)
    anas_ids = {
        "responsible_user_id": (await api_client.get("/api/me")).json()["id"],
        "category_id": (await category(api_client))["id"],
        "payment_method_id": anas_card["id"],
    }
    await switch_to_beto(api_client, db_session)

    url = f"{URL}/{plan['id']}"
    assert (await api_client.get(url)).status_code == 404
    assert (await patch(api_client, plan, name="Mío")).status_code == 404
    assert (await api_client.delete(url)).status_code == 404
    assert (await pay_off(api_client, plan, "2026-12")).status_code == 404
    assert (await api_client.delete(f"{url}/payoff")).status_code == 404
    body = (await api_client.get(URL)).json()
    assert body["items"] == []
    assert body["summary"]["active_count"] == 0

    # Nor can Beto point his own plans at Ana's data.
    card = await create_card(api_client)
    for field, value in anas_ids.items():
        response = await post(api_client, card, **{field: value})
        assert_field_error(response, field, "not_in_household")
