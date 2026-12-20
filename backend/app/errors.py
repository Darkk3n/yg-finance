"""One error format for the whole API (docs/API.md §7).

Every error response has the body `{"code": "...", ...}` with a stable English `code` that the
frontend maps to a Spanish message. Code raises `ApiError`; the handlers registered here turn it,
and every other kind of error, into that shape.
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """An error with a stable `code` for the client, e.g. `ApiError(409, "category_in_use")`."""

    def __init__(
        self,
        status_code: int,
        code: str,
        *,
        details: dict[str, Any] | None = None,
        field: str | None = None,
        fields: list[FieldError] | None = None,
    ) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.details = details
        self.field = field
        self.fields = fields

    # A `@classmethod` gets the class as `cls` instead of an instance: here, a named constructor
    # (≈ a static factory method in C#).
    @classmethod
    def invalid_field(cls, field: str, code: str) -> ApiError:
        """A 422 `validation_error` found by a service rather than by Pydantic (a rule that needs
        the stored row or the database), in the same shape: `fields: [{field, code}]`."""
        return cls(422, "validation_error", fields=[FieldError(field=field, code=code)])


class FieldError(BaseModel):
    field: str | None  # "amount", "items.0.name"; None when the error is about the whole body
    code: str  # Pydantic's error type, e.g. "missing", "string_too_long", "greater_than"


class ErrorResponse(BaseModel):
    """Body of every error (used in routes' `responses=`). Keys left empty are omitted."""

    code: str
    field: str | None = None  # set for field-level business errors, e.g. "name"
    details: dict[str, Any] | None = None
    fields: list[FieldError] | None = None  # only for code "validation_error"


# Codes for errors that FastAPI/Starlette raise themselves (unknown route, wrong method...).
_HTTP_STATUS_CODES = {
    401: "not_authenticated",
    404: "not_found",
    405: "method_not_allowed",
}


def _json(status_code: int, body: BaseModel, headers: dict[str, str] | None = None) -> JSONResponse:
    # exclude_none: optional keys (field, details) are left out instead of sent as null.
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(mode="json", exclude_none=True),
        headers=headers,
    )


async def _api_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    body = ErrorResponse(code=exc.code, field=exc.field, details=exc.details, fields=exc.fields)
    return _json(exc.status_code, body)


async def _validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    fields: list[FieldError] = []
    for error in exc.errors():
        # loc looks like ("body", "amount") or ("query", "from"); drop where it came from.
        path = [str(part) for part in error["loc"][1:]]
        fields.append(FieldError(field=".".join(path) or None, code=error["type"]))
    return _json(422, ErrorResponse(code="validation_error", fields=fields))


async def _http_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = _HTTP_STATUS_CODES.get(exc.status_code, "http_error")
    # Keep headers such as `Allow` on a 405.
    return _json(exc.status_code, ErrorResponse(code=code), headers=exc.headers)


async def _unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Never leak the message or stack trace to the client; log it on the server instead.
    logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return _json(500, ErrorResponse(code="internal_error"))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(Exception, _unexpected_error_handler)
