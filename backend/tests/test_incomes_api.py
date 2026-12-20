"""Incomes through the HTTP API (`/api/incomes`). Needs local Postgres (`pnpm db:up`)."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from tests.auth_helpers import switch_to_beto
from tests.fake_authenticator import FakeAuthenticator

URL = "/api/incomes"
NO_ID = "00000000-0000-0000-0000-000000000000"


async def my_id(client: AsyncClient) -> str:
    response = await client.get("/api/me")
    return response.json()["id"]


async def add_partner(client: AsyncClient, db_session: AsyncSession) -> str:
    """A second member in the signed-in user's household (no passkey needed for these tests)."""
    household_id = await db_session.scalar(
        select(User.household_id).where(User.id == uuid.UUID(await my_id(client)))
    )
    partner = User(household_id=household_id, display_name="Luis", email="luis@example.com")
    db_session.add(partner)
    await db_session.flush()
    return str(partner.id)


async def income_body(client: AsyncClient, **overrides: Any) -> dict[str, Any]:
    """A valid POST body (Ana's salary); keyword arguments replace or add fields."""
    return {
        "user_id": await my_id(client),
        "name": "Salario",
        "amount": "18500.00",
        "recurrence": "every_pay_period",
        "start_month": "2026-01",
        **overrides,
    }


async def create_income(client: AsyncClient, **overrides: Any) -> dict:
    response = await client.post(URL, json=await income_body(client, **overrides))
    assert response.status_code == 201, response.text
    return response.json()


async def list_incomes(client: AsyncClient) -> list[dict]:
    response = await client.get(URL)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def field_errors(response: Any) -> list[dict]:
    assert response.status_code == 422, response.text
    assert response.json()["code"] == "validation_error"
    return response.json()["fields"]


# --- Auth -----------------------------------------------------------------------------------


async def test_without_session_is_401(api_client: AsyncClient) -> None:
    response = await api_client.get(URL)
    assert response.status_code == 401


# --- Create and read ------------------------------------------------------------------------


async def test_create_income(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    created = await create_income(api_client, name="  Salario  ", amount="18500", pay_half=1)

    assert created["user_id"] == await my_id(api_client)
    assert created["name"] == "Salario"  # trimmed
    assert created["amount"] == "18500.00"  # always two decimals, as a string
    assert created["recurrence"] == "every_pay_period"
    assert created["pay_half"] is None  # every quincena: the half sent is dropped
    assert created["start_month"] == "2026-01"
    assert created["end_month"] is None
    assert created["notes"] is None
    assert created["replaces_id"] is None
    assert created["is_ended"] is False

    response = await api_client.get(f"{URL}/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


async def test_one_time_income_is_a_single_month(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    created = await create_income(
        api_client,
        name="Aguinaldo",
        recurrence="one_time",
        pay_half=2,
        start_month="2026-12",
        end_month="2027-06",  # ignored: one time means one month
    )
    assert created["end_month"] == "2026-12"
    assert created["pay_half"] == 2


async def test_monthly_needs_a_quincena(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.post(URL, json=await income_body(api_client, recurrence="monthly"))
    assert field_errors(response) == [{"field": "pay_half", "code": "missing"}]


async def test_the_partner_can_receive_an_income(
    api_client: AsyncClient, ana: FakeAuthenticator, db_session: AsyncSession
) -> None:
    partner_id = await add_partner(api_client, db_session)
    created = await create_income(api_client, user_id=partner_id, name="Vales")
    assert created["user_id"] == partner_id


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"start_month": "2026-13"}, "start_month"),
        ({"start_month": "2026-12-01"}, "start_month"),  # a month, not a date
        ({"start_month": "dic 2026"}, "start_month"),
        ({"end_month": "2025-12"}, "end_month"),  # before the start
        ({"amount": "0"}, "amount"),
        ({"amount": "-5"}, "amount"),
        ({"amount": "10.005"}, "amount"),  # three decimals
        ({"amount": "12345678901.00"}, "amount"),  # over NUMERIC(12,2)
        ({"name": "   "}, "name"),
        ({"name": "x" * 41}, "name"),
        ({"notes": "x" * 501}, "notes"),
        ({"pay_half": 3}, "pay_half"),
        ({"recurrence": "weekly"}, "recurrence"),
        ({"user_id": NO_ID}, "user_id"),
        ({"household_id": NO_ID}, "household_id"),  # never accepted from the body
    ],
)
async def test_invalid_bodies_are_422(
    api_client: AsyncClient, ana: FakeAuthenticator, overrides: dict[str, Any], field: str
) -> None:
    response = await api_client.post(URL, json=await income_body(api_client, **overrides))
    assert [error["field"] for error in field_errors(response)] == [field]


async def test_someone_from_another_household_cant_receive_it(
    api_client: AsyncClient, ana: FakeAuthenticator, db_session: AsyncSession
) -> None:
    anas_id = await my_id(api_client)
    await switch_to_beto(api_client, db_session)

    response = await api_client.post(URL, json=await income_body(api_client, user_id=anas_id))
    assert field_errors(response) == [{"field": "user_id", "code": "not_in_household"}]


# --- List -----------------------------------------------------------------------------------


async def test_list_by_name_with_ended_ones_marked(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    await create_income(api_client, name="Salario")
    await create_income(api_client, name="bono", start_month="2020-01", end_month="2020-06")

    items = await list_incomes(api_client)
    assert [(item["name"], item["is_ended"]) for item in items] == [
        ("bono", True),  # ended in 2020: "Terminados"
        ("Salario", False),
    ]


# --- Edit -----------------------------------------------------------------------------------


async def test_edit_fields(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    created = await create_income(api_client, end_month="2027-12", notes="Nómina")

    response = await api_client.patch(
        f"{URL}/{created['id']}",
        json={"name": "Sueldo", "end_month": None, "notes": "  "},
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["name"] == "Sueldo"
    assert updated["end_month"] is None  # null clears it: "Sin fin"
    assert updated["notes"] is None  # only spaces = no notes
    assert updated["amount"] == created["amount"]  # not sent, unchanged


async def test_correcting_the_amount_keeps_no_history(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    created = await create_income(api_client)
    response = await api_client.patch(f"{URL}/{created['id']}", json={"amount": "18600"})

    assert response.json()["amount"] == "18600.00"
    assert response.json()["replaces_id"] is None
    assert len(await list_incomes(api_client)) == 1


async def test_switching_recurrence_applies_its_rules(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    created = await create_income(api_client, recurrence="monthly", pay_half=2)
    item = f"{URL}/{created['id']}"

    response = await api_client.patch(item, json={"recurrence": "every_pay_period"})
    assert response.json()["pay_half"] is None

    response = await api_client.patch(item, json={"recurrence": "monthly"})  # no quincena now
    assert field_errors(response) == [{"field": "pay_half", "code": "missing"}]


async def test_null_is_refused_for_required_fields(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    created = await create_income(api_client)
    response = await api_client.patch(f"{URL}/{created['id']}", json={"name": None})
    assert field_errors(response) == [{"field": "name", "code": "value_error"}]


async def test_end_before_start_is_refused_on_edit(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    created = await create_income(api_client, start_month="2026-06")
    response = await api_client.patch(f"{URL}/{created['id']}", json={"end_month": "2026-05"})
    assert field_errors(response) == [{"field": "end_month", "code": "end_before_start"}]


# --- Amount changes and history -------------------------------------------------------------


async def test_amount_change_keeps_the_old_amount_in_the_history(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    old = await create_income(api_client, start_month="2020-01")

    response = await api_client.post(
        f"{URL}/{old['id']}/amount-changes",
        json={"amount": "19500", "effective_month": "2021-03"},
    )
    assert response.status_code == 201, response.text
    new = response.json()
    assert new["amount"] == "19500.00"
    assert new["start_month"] == "2021-03"
    assert new["end_month"] is None  # same end as the old row
    assert new["replaces_id"] == old["id"]
    assert new["name"] == old["name"]

    # The list shows the income once, with its new amount.
    assert [item["id"] for item in await list_incomes(api_client)] == [new["id"]]

    response = await api_client.get(f"{URL}/{new['id']}/history")
    history = response.json()["items"]
    assert [(row["amount"], row["start_month"], row["end_month"]) for row in history] == [
        ("18500.00", "2020-01", "2021-02"),  # ended the month before
    ]
    assert history[0]["is_ended"] is True


async def test_history_is_newest_first(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    first = await create_income(api_client, start_month="2020-01")
    second = (
        await api_client.post(
            f"{URL}/{first['id']}/amount-changes",
            json={"amount": "19000", "effective_month": "2021-01"},
        )
    ).json()
    third = (
        await api_client.post(
            f"{URL}/{second['id']}/amount-changes",
            json={"amount": "20000", "effective_month": "2022-01"},
        )
    ).json()

    history = (await api_client.get(f"{URL}/{third['id']}/history")).json()["items"]
    assert [row["id"] for row in history] == [second["id"], first["id"]]


@pytest.mark.parametrize(
    ("overrides", "effective_month"),
    [
        ({}, "2026-01"),  # the first month: that's a correction (PATCH)
        ({}, "2025-12"),  # before the income started
        ({"end_month": "2026-06"}, "2026-07"),  # after it ended
        ({"recurrence": "one_time", "pay_half": 1}, "2026-02"),  # one month only
    ],
)
async def test_amount_change_month_must_fall_within_the_income(
    api_client: AsyncClient,
    ana: FakeAuthenticator,
    overrides: dict[str, Any],
    effective_month: str,
) -> None:
    created = await create_income(api_client, start_month="2026-01", **overrides)
    response = await api_client.post(
        f"{URL}/{created['id']}/amount-changes",
        json={"amount": "1.00", "effective_month": effective_month},
    )
    assert field_errors(response) == [{"field": "effective_month", "code": "out_of_range"}]


async def test_replaced_rows_are_read_only(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    old = await create_income(api_client, start_month="2020-01")
    await api_client.post(
        f"{URL}/{old['id']}/amount-changes", json={"amount": "1.00", "effective_month": "2021-01"}
    )
    item = f"{URL}/{old['id']}"

    for response in [
        await api_client.patch(item, json={"name": "Otro"}),
        await api_client.delete(item),
        await api_client.post(
            f"{item}/amount-changes", json={"amount": "2.00", "effective_month": "2020-06"}
        ),
    ]:
        assert response.status_code == 409
        assert response.json() == {"code": "income_superseded"}

    assert (await api_client.get(item)).status_code == 200  # still readable


# --- Delete ---------------------------------------------------------------------------------


async def test_delete_removes_the_income_with_its_history(
    api_client: AsyncClient, ana: FakeAuthenticator
) -> None:
    old = await create_income(api_client, start_month="2020-01")
    new = (
        await api_client.post(
            f"{URL}/{old['id']}/amount-changes",
            json={"amount": "1.00", "effective_month": "2021-01"},
        )
    ).json()

    response = await api_client.delete(f"{URL}/{new['id']}")
    assert response.status_code == 204

    assert (await api_client.get(f"{URL}/{new['id']}")).status_code == 404
    assert (await api_client.get(f"{URL}/{old['id']}")).status_code == 404
    assert await list_incomes(api_client) == []


# --- Household scope ------------------------------------------------------------------------


async def test_another_households_income_is_404(
    api_client: AsyncClient, ana: FakeAuthenticator, db_session: AsyncSession
) -> None:
    anas = await create_income(api_client)
    await switch_to_beto(api_client, db_session)

    item = f"{URL}/{anas['id']}"
    assert (await api_client.get(item)).status_code == 404
    assert (await api_client.patch(item, json={"name": "Mío"})).status_code == 404
    assert (await api_client.delete(item)).status_code == 404
    assert (await api_client.get(f"{item}/history")).status_code == 404
    response = await api_client.post(
        f"{item}/amount-changes", json={"amount": "1.00", "effective_month": "2027-01"}
    )
    assert response.status_code == 404
    assert await list_incomes(api_client) == []


async def test_unknown_id_is_404(api_client: AsyncClient, ana: FakeAuthenticator) -> None:
    response = await api_client.get(f"{URL}/{NO_ID}")
    assert response.status_code == 404
    assert response.json() == {"code": "not_found"}
