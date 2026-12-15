"""Tables from step 3a: the category seed and the name rules of cards and categories."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, Household, PaymentMethod, PaymentMethodKind
from app.services import invites
from app.services.categories import DEFAULT_CATEGORY_NAMES


@pytest.fixture
async def household(db_session: AsyncSession) -> Household:
    return await invites.create_household(db_session, "Casa")


def card(household: Household, name: str) -> PaymentMethod:
    return PaymentMethod(
        household_id=household.id,
        name=name,
        kind=PaymentMethodKind.CREDIT_CARD,
        pay_half=1,
        statement_cut_day=5,
        due_day=24,
    )


async def test_new_household_gets_the_default_categories_in_order(
    db_session: AsyncSession, household: Household
) -> None:
    rows = await db_session.scalars(
        select(Category).where(Category.household_id == household.id).order_by(Category.sort_order)
    )
    categories = list(rows)
    assert [category.name for category in categories] == list(DEFAULT_CATEGORY_NAMES)
    assert [category.sort_order for category in categories] == list(range(1, 13))
    assert all(category.created_by_user_id is None for category in categories)  # system rows


async def test_card_names_are_unique_ignoring_case(
    db_session: AsyncSession, household: Household
) -> None:
    db_session.add(card(household, "BBVA"))
    await db_session.flush()

    db_session.add(card(household, "bbva"))
    # `pytest.raises` as a context manager ≈ Assert.ThrowsAsync around the block.
    with pytest.raises(IntegrityError):
        await db_session.flush()


async def test_a_deleted_cards_name_can_be_used_again(
    db_session: AsyncSession, household: Household
) -> None:
    old = card(household, "Sears")
    db_session.add(old)
    await db_session.flush()
    old.deleted_at = datetime.now(UTC)
    await db_session.flush()

    db_session.add(card(household, "Sears"))
    await db_session.flush()  # no error


async def test_another_household_can_use_the_same_names(db_session: AsyncSession) -> None:
    first = await invites.create_household(db_session, "Casa 1")
    second = await invites.create_household(db_session, "Casa 2")  # both seeded "Vivienda"…
    db_session.add_all([card(first, "BBVA"), card(second, "BBVA")])
    await db_session.flush()


async def test_category_names_are_unique_ignoring_case(
    db_session: AsyncSession, household: Household
) -> None:
    db_session.add(Category(household_id=household.id, name="vivienda", sort_order=13))
    with pytest.raises(IntegrityError):
        await db_session.flush()
