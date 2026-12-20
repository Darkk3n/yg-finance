"""Request and response bodies for categories (`/api/categories`)."""

import uuid

from pydantic import BaseModel, Field

from app.schemas.common import Name, RequestModel, UpdateModel


class CategoryCreate(RequestModel):
    """POST /api/categories. The new category goes to the end of the list."""

    name: Name


class CategoryUpdate(UpdateModel):
    """PATCH /api/categories/{id}. Renaming changes the name everywhere, past expenses included."""

    name: Name | None = None


class CategoryOrderUpdate(RequestModel):
    """PUT /api/categories/order: every category of the household, in the new order."""

    # max_length on a list limits the number of items (a sanity cap; households have ~12).
    ids: list[uuid.UUID] = Field(max_length=500)


class CategoryRead(BaseModel):
    id: uuid.UUID
    name: str
    # The set-aside fund that covers it ("La cubre el fondo Comida y Despensa"), or null.
    covered_by: str | None


class CategoryList(BaseModel):
    """Always in the household's order (`sort_order`), the one every category picker uses."""

    items: list[CategoryRead]
