"""Building blocks shared by request and response schemas."""

import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Any, ClassVar, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    StringConstraints,
    ValidationInfo,
    WithJsonSchema,
    field_validator,
)

# The name of a card, category, income, recurring expense, installment plan, vehicle, station or
# household (DATA_MODEL §5 text limits): surrounding spaces removed, then 1 to 40 characters.
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]

# `Literal[1, 2]` accepts only those two values, and OpenAPI shows them as an enum, so the
# generated TypeScript type is `1 | 2` rather than `number`.
PayHalf = Literal[1, 2]


def _two_decimals(value: Decimal) -> Decimal:
    # "18500" and "18500.0" become 18500.00, so responses always read "18500.00" (API.md §6).
    return value.quantize(Decimal("0.01"))


# An amount of money: a positive decimal with at most 2 decimals and 10 digits before the point,
# matching NUMERIC(12,2). JSON sends it as a string ("18500.00"); Pydantic returns it as one too.
Money = Annotated[
    Decimal, Field(gt=0, max_digits=12, decimal_places=2), AfterValidator(_two_decimals)
]


def _empty_to_none(value: str) -> str | None:
    return value or None  # an empty string is falsy, so "" → None


# Free-text notes (DATA_MODEL §5: 500 characters). Only spaces = no notes, stored as NULL.
Notes = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=500), AfterValidator(_empty_to_none)
]

_MONTH_PATTERN = re.compile(r"(\d{4})-(\d{2})")


def _parse_month(value: Any) -> Any:
    """ "2027-01" → date(2027, 1, 1). Anything else is left for Pydantic's `date` check."""
    if isinstance(value, str):
        match = _MONTH_PATTERN.fullmatch(value)
        if match is None:
            raise ValueError("expected a month as YYYY-MM")
        # date() raises ValueError for month 13, which Pydantic reports as a 422.
        return date(int(match[1]), int(match[2]), 1)
    return value


def _first_of_month(value: date) -> date:
    if value.day != 1:
        raise ValueError("a month is stored as its first day")
    return value


# A month: "YYYY-MM" in JSON (API.md §6), a `date` on the first day in Python and Postgres
# (DATA_MODEL §2.1). BeforeValidator runs before Pydantic's own `date` parsing, PlainSerializer
# replaces how it is written out, and WithJsonSchema tells OpenAPI (and so TypeScript) it's a
# string. ≈ a custom JsonConverter<DateOnly> in System.Text.Json.
Month = Annotated[
    date,
    BeforeValidator(_parse_month),
    AfterValidator(_first_of_month),
    # when_used="json": model_dump() keeps the date for the database; only JSON gets "2027-01".
    PlainSerializer(lambda value: value.strftime("%Y-%m"), return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "pattern": r"^\d{4}-\d{2}$", "examples": ["2027-01"]}),
]


class RequestModel(BaseModel):
    """Base for request bodies: unknown fields are a 422 (API.md §6), so a client can never sneak
    in `household_id` or `created_by_user_id`."""

    model_config = ConfigDict(extra="forbid")


class UpdateModel(RequestModel):
    """Base for PATCH bodies (API.md §3): every field is optional and only the fields sent change.

    Declare fields as `name: SomeType | None = None`. "Not sent" and "sent as null" are different:
    a field left out keeps its value, while an explicit `null` is rejected here (`422`, code
    `value_error`). The handler reads only the sent fields with `model_dump(exclude_unset=True)`.
    Fields that may really be cleared (e.g. `end_month`: "Sin fin") are listed in
    `nullable_fields`; for them `null` means "clear it".
    """

    # `ClassVar`: a setting of the class, not a field of the JSON body (≈ a `static` member).
    # Subclasses override it: `nullable_fields = frozenset({"notes"})`.
    nullable_fields: ClassVar[frozenset[str]] = frozenset()

    # "*" = every field, including those of subclasses. Pydantic does not validate defaults, so
    # this runs only for fields present in the JSON. `info.field_name` says which one it is.
    @field_validator("*")
    @classmethod
    def reject_null(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.field_name not in cls.nullable_fields:
            raise ValueError("this field cannot be null")
        return value


class AmountChangeCreate(RequestModel):
    """POST /api/<collection>/{id}/amount-changes: "¿Cambió el monto?" → "Cambiar desde <mes>"."""

    amount: Money
    effective_month: Month  # the first month with the new amount
