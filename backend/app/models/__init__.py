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
from app.models.incomes import Income
from app.models.installment_plans import InstallmentPlan
from app.models.payment_methods import PaymentMethod, PaymentMethodKind
from app.models.recurrence import RecurrenceKind
from app.models.recurring_expenses import RecurringExpense

__all__ = [
    "AuthAttempt",
    "AuthChallenge",
    "Category",
    "ChallengePurpose",
    "Household",
    "Income",
    "InstallmentPlan",
    "Invite",
    "Passkey",
    "PaymentMethod",
    "PaymentMethodKind",
    "RecoveryCode",
    "RecurrenceKind",
    "RecurringExpense",
    "Session",
    "User",
]
