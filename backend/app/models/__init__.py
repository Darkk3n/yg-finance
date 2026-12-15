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
from app.models.categories import Category
from app.models.payment_methods import PaymentMethod, PaymentMethodKind

__all__ = [
    "AuthAttempt",
    "AuthChallenge",
    "Category",
    "ChallengePurpose",
    "Household",
    "Invite",
    "Passkey",
    "PaymentMethod",
    "PaymentMethodKind",
    "RecoveryCode",
    "Session",
    "User",
]
