"""Categories: `/api/categories` (UI_DESIGN §4.12)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.db import get_session
from app.errors import ErrorResponse
from app.models import Category
from app.schemas.categories import (
    CategoryCreate,
    CategoryList,
    CategoryOrderUpdate,
    CategoryRead,
    CategoryUpdate,
)
from app.services import categories

router = APIRouter(
    prefix="/categories", tags=["categories"], responses={401: {"model": ErrorResponse}}
)

Db = Annotated[AsyncSession, Depends(get_session)]


async def _read(db: AsyncSession, category: Category) -> CategoryRead:
    funds = await categories.covering_funds(db, category)
    # `funds[0] if funds else None` is C#'s `funds.Count > 0 ? funds[0] : null`.
    return CategoryRead(id=category.id, name=category.name, covered_by=funds[0] if funds else None)


async def _list(db: AsyncSession, rows: list[Category]) -> CategoryList:
    return CategoryList(items=[await _read(db, row) for row in rows])


@router.get("", response_model=CategoryList)
async def list_categories(user: CurrentUser, db: Db) -> CategoryList:
    return await _list(db, await categories.list_categories(db, user.household_id))


@router.post(
    "", status_code=201, response_model=CategoryRead, responses={409: {"model": ErrorResponse}}
)
async def create_category(body: CategoryCreate, user: CurrentUser, db: Db) -> CategoryRead:
    created = await categories.create_category(db, user.household_id, user.id, body.name)
    return await _read(db, created)


# Declared before "/{category_id}" routes: paths are matched in order, and "order" is not a
# UUID anyway, but keeping literal paths first avoids surprises (same rule as ASP.NET routing).
@router.put("/order", response_model=CategoryList, responses={409: {"model": ErrorResponse}})
async def reorder_categories(body: CategoryOrderUpdate, user: CurrentUser, db: Db) -> CategoryList:
    """Save the order of the whole list: `ids` holds every category exactly once."""
    return await _list(db, await categories.reorder_categories(db, user.household_id, body.ids))


@router.get(
    "/{category_id}", response_model=CategoryRead, responses={404: {"model": ErrorResponse}}
)
async def read_category(category_id: uuid.UUID, user: CurrentUser, db: Db) -> CategoryRead:
    return await _read(db, await categories.get_category(db, user.household_id, category_id))


@router.patch(
    "/{category_id}",
    response_model=CategoryRead,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def update_category(
    category_id: uuid.UUID, body: CategoryUpdate, user: CurrentUser, db: Db
) -> CategoryRead:
    changes = body.model_dump(exclude_unset=True)
    if "name" in changes:
        category = await categories.rename_category(
            db, user.household_id, category_id, changes["name"]
        )
    else:  # PATCH with {} changes nothing and returns the category (API.md §3)
        category = await categories.get_category(db, user.household_id, category_id)
    return await _read(db, category)


@router.delete(
    "/{category_id}",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def delete_category(category_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """Soft delete; blocked while a fund covers it or a budget uses it (409 category_in_use)."""
    await categories.delete_category(db, user.household_id, category_id)
