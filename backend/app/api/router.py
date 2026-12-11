"""Top-level API router: every route lives under /api."""

from fastapi import APIRouter

from app.api import health
from app.errors import ValidationErrorResponse

# Declaring 422 here replaces FastAPI's default validation-error schema in OpenAPI with ours
# (app/errors.py), so the generated frontend types match what the API really sends.
api_router = APIRouter(prefix="/api", responses={422: {"model": ValidationErrorResponse}})
api_router.include_router(health.router)
