"""Tables from step 4a: the CHECK constraints of incomes, recurring expenses and installment plans.

Each bad row must be refused by the database itself, by the constraint named in the test (the
API validates too, but the database is the last line of defense).
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Base
from app.models import (
    Category,
    Household,
    Income,
    InstallmentPlan,
    PaymentMethod,
    PaymentMethodKind,
    RecurrenceKind,
    RecurringExpense,
    User,
)
from app.services import invites


@pytest.fixture
async def household(db_session: AsyncSession) -> Household:
    return await invites.create_household(db_session, "Casa")


@pytest.fixture
async def user(db_session: AsyncSession, household: Household) -> User:
    user = User(household_id=household.id, display_name="Ana", email="ana@example.com")
    db_session.add(user)
    await db_session.flush()
    return user


async def first_category_id(db_session: AsyncSession, household: Household) -> uuid.UUID:
    """One of the household's seeded categories."""
    category_id = await db_session.scalar(
        select(Category.id).where(Category.household_id == household.id).limit(1)
    )
    assert category_id is not None
    return category_id


@pytest.fixture
async def card(db_session: AsyncSession, household: Household) -> PaymentMethod:
    card = PaymentMethod(
        household_id=household.id,
        name="BBVA G",
        kind=PaymentMethodKind.CREDIT_CARD,
        pay_half=1,
        statement_cut_day=5,
        due_day=24,
    )
    db_session.add(card)
    await db_session.flush()
    return card


def income(household: Household, user: User, **overrides: Any) -> Income:
    fields: dict[str, Any] = {
        "household_id": household.id,
        "user_id": user.id,
        "name": "Salario",
        "amount": Decimal("18500.00"),
        "recurrence": RecurrenceKind.EVERY_PAY_PERIOD,
        "pay_half": None,
        "start_month": date(2026, 12, 1),
        "end_month": None,
    }
    return Income(**{**fields, **overrides})


def recurring(household: Household, **overrides: Any) -> RecurringExpense:
    fields: dict[str, Any] = {
        "household_id": household.id,
        "name": "Luz",
        "amount": Decimal("150.00"),
        "recurrence": RecurrenceKind.EVERY_PAY_PERIOD,
        "start_month": date(2026, 12, 1),
    }
    return RecurringExpense(**{**fields, **overrides})


def plan(household: Household, card: PaymentMethod, **overrides: Any) -> InstallmentPlan:
    fields: dict[str, Any] = {
        "household_id": household.id,
        "payment_method_id": card.id,
        "name": "Mac",
        "total_amount": Decimal("24999.00"),
        "installment_count": 18,
        "installment_amount": Decimal("1388.83"),
        "first_charge_month": date(2026, 10, 1),
    }
    return InstallmentPlan(**{**fields, **overrides})


async def refused_by(db_session: AsyncSession, row: Base) -> str:
    """Insert `row`, expect the database to refuse it; returns the constraint's name."""
    db_session.add(row)
    with pytest.raises(IntegrityError) as caught:
        await db_session.flush()
    # `caught.value` is the exception; `.orig.diag` holds Postgres' error fields.
    return caught.value.orig.diag.constraint_name  # type: ignore[union-attr]


# --- Valid rows -------------------------------------------------------------------------------


async def test_valid_rows_are_stored(
    db_session: AsyncSession, household: Household, user: User, card: PaymentMethod
) -> None:
    db_session.add_all(
        [
            income(household, user),
            income(
                household,
                user,
                name="Aguinaldo",
                recurrence=RecurrenceKind.ONE_TIME,
                pay_half=2,
                end_month=date(2026, 12, 1),
            ),
            recurring(
                household,
                name="Netflix",
                payment_method_id=card.id,
                pay_half=1,
                recurrence=RecurrenceKind.MONTHLY,
            ),
            recurring(
                household,
                name="Comida y Despensa",
                covers_category_id=await first_category_id(db_session, household),
            ),
            # Paid off in its last month: still within the plan.
            plan(
                household,
                card,
                paid_off_month=date(2028, 3, 1),
                payoff_amount_override=Decimal("1388.83"),
            ),
        ]
    )
    await db_session.flush()


# --- Incomes (the same rules apply to recurring expenses) -------------------------------------


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"amount": Decimal("0")}, "ck_incomes_amount_positive"),
        ({"pay_half": 1}, "ck_incomes_pay_half_by_recurrence"),  # every quincena has no half
        ({"recurrence": RecurrenceKind.MONTHLY}, "ck_incomes_pay_half_by_recurrence"),
        (
            {"recurrence": RecurrenceKind.ONE_TIME, "pay_half": 1},  # no end_month
            "ck_incomes_one_time_single_month",
        ),
        ({"start_month": date(2026, 12, 15)}, "ck_incomes_start_month_first_of_month"),
        ({"end_month": date(2027, 1, 31)}, "ck_incomes_end_month_first_of_month"),
        ({"end_month": date(2026, 11, 1)}, "ck_incomes_end_after_start"),
    ],
)
async def test_income_rules(
    db_session: AsyncSession,
    household: Household,
    user: User,
    overrides: dict[str, Any],
    constraint: str,
) -> None:
    assert await refused_by(db_session, income(household, user, **overrides)) == constraint


# --- Recurring expenses -----------------------------------------------------------------------


async def test_a_card_cannot_charge_every_quincena(
    db_session: AsyncSession, household: Household, card: PaymentMethod
) -> None:
    row = recurring(household, payment_method_id=card.id)
    assert await refused_by(db_session, row) == "ck_recurring_expenses_card_not_every_pay_period"


async def test_a_fund_is_paid_in_cash(
    db_session: AsyncSession, household: Household, card: PaymentMethod
) -> None:
    category_id = await first_category_id(db_session, household)
    row = recurring(
        household,
        payment_method_id=card.id,
        recurrence=RecurrenceKind.MONTHLY,
        pay_half=1,
        covers_category_id=category_id,
    )
    assert await refused_by(db_session, row) == "ck_recurring_expenses_fund_is_cash"


# --- Installment plans ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"installment_count": 0}, "ck_installment_plans_installment_count_positive"),
        ({"installment_amount": Decimal("0")}, "ck_installment_plans_installment_amount_positive"),
        (
            {"first_charge_month": date(2026, 10, 5)},
            "ck_installment_plans_first_charge_month_first_of_month",
        ),
        ({"paid_off_month": date(2026, 12, 1)}, "ck_installment_plans_paid_off_has_amount"),
        (
            # The plan's last month is 2028-03; a month later is outside it.
            {"paid_off_month": date(2028, 4, 1), "payoff_amount_override": Decimal("1.00")},
            "ck_installment_plans_paid_off_within_plan",
        ),
        (
            {"paid_off_month": date(2026, 9, 1), "payoff_amount_override": Decimal("1.00")},
            "ck_installment_plans_paid_off_within_plan",
        ),
    ],
)
async def test_installment_plan_rules(
    db_session: AsyncSession,
    household: Household,
    card: PaymentMethod,
    overrides: dict[str, Any],
    constraint: str,
) -> None:
    assert await refused_by(db_session, plan(household, card, **overrides)) == constraint
