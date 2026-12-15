"""Building blocks shared by request and response schemas."""

from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator


class RequestModel(BaseModel):
    """Base for request bodies: unknown fields are a 422 (API.md §6), so a client can never sneak
    in `household_id` or `created_by_user_id`."""

    model_config = ConfigDict(extra="forbid")


class UpdateModel(RequestModel):
    """Base for PATCH bodies (API.md §3): every field is optional and only the fields sent change.

    Declare fields as `name: SomeType | None = None`. "Not sent" and "sent as null" are different:
    a field left out keeps its value, while an explicit `null` is rejected here (`422`, code
    `value_error`). The handler reads only the sent fields with `model_dump(exclude_unset=True)`.
    A field that may really be cleared will need its own handling when one appears.
    """

    # "*" = every field, including those of subclasses. Pydantic does not validate defaults, so
    # this runs only for fields present in the JSON.
    @field_validator("*")
    @classmethod
    def reject_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("this field cannot be null")
        return value
