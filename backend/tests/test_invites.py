from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.security.codes import hash_code
from app.services import invites


async def test_create_invite_stores_only_the_hash(db_session: AsyncSession) -> None:
    household = await invites.create_household(db_session, "  Casa de prueba  ")

    created = await invites.create_invite(db_session, household.id, "  Person@Example.COM ")

    assert household.name == "Casa de prueba"
    assert created.invite.email == "person@example.com"
    assert created.invite.code_hash == hash_code(created.token)
    assert created.invite.used_at is None
    assert created.link.endswith(f"/invite/{created.token}")


async def test_invite_expires_after_the_given_days(db_session: AsyncSession) -> None:
    household = await invites.create_household(db_session, "Casa")

    created = await invites.create_invite(db_session, household.id, "a@example.com", days=3)

    expected = datetime.now(UTC) + timedelta(days=3)
    assert abs(created.invite.expires_at - expected) < timedelta(seconds=5)


async def test_invalid_email_is_rejected(db_session: AsyncSession) -> None:
    household = await invites.create_household(db_session, "Casa")

    with pytest.raises(ValidationError):
        await invites.create_invite(db_session, household.id, "not-an-email")


async def test_days_must_be_positive(db_session: AsyncSession) -> None:
    household = await invites.create_household(db_session, "Casa")

    with pytest.raises(ValueError):
        await invites.create_invite(db_session, household.id, "a@example.com", days=0)
