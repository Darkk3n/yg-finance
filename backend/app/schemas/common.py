"""Building blocks shared by request and response schemas."""

from pydantic import BaseModel, ConfigDict


class RequestModel(BaseModel):
    """Base for request bodies: unknown fields are a 422 (API.md §6), so a client can never sneak
    in `household_id` or `created_by_user_id`."""

    model_config = ConfigDict(extra="forbid")
