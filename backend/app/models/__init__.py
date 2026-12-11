"""ORM models. Importing this package registers every table on `Base.metadata`.

Alembic's env.py imports it so `alembic revision --autogenerate` can see all tables.
"""

from app.models.auth import (
    AuthAttempt,
    AuthChallenge,
    ChallengePurpose,
    Household,
    Invite,
    Passkey,
    RecoveryCode,
    Session,
    User,
)

__all__ = [
    "AuthAttempt",
    "AuthChallenge",
    "ChallengePurpose",
    "Household",
    "Invite",
    "Passkey",
    "RecoveryCode",
    "Session",
    "User",
]
