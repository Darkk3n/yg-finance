"""Top-level API router: every route lives under /api."""

from fastapi import APIRouter

from app.api import (
    auth,
    categories,
    dev,
    health,
    household,
    incomes,
    installment_plans,
    invites,
    me,
    payment_methods,
    recoveries,
    recurring_expenses,
    sessions,
    users,
)
from app.errors import ErrorResponse

# Declaring 422 here replaces FastAPI's default validation-error schema in OpenAPI with ours
# (app/errors.py), so the generated frontend types match what the API really sends.
api_router = APIRouter(prefix="/api", responses={422: {"model": ErrorResponse}})
api_router.include_router(health.router)
api_router.include_router(invites.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(sessions.router)
api_router.include_router(recoveries.router)
api_router.include_router(me.router)
api_router.include_router(household.router)
api_router.include_router(payment_methods.router)
api_router.include_router(categories.router)
api_router.include_router(incomes.router)
api_router.include_router(recurring_expenses.router)
api_router.include_router(installment_plans.router)
api_router.include_router(dev.router)  # answers 404 unless DEV_LOGIN is on
