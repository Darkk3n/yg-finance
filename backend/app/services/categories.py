"""Categories (DATA_MODEL §5.3, UI_DESIGN §4.12): the seed list, and list, add, rename, reorder
and delete.

Every function takes the caller's household id from the session and filters by it, so another
household's category answers 404, exactly like one that doesn't exist (API.md §7). Each function
that changes data is one complete change and commits (except the seed, see below).
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import Category, RecurringExpense
from app.services import households
from app.services.unique_names import commit_checking_name

# The starting list for every new household, in this order. Spanish: users see these names.
DEFAULT_CATEGORY_NAMES = (
    "Vivienda",
    "Supermercado",
    "Restaurantes y comida a domicilio",
    "Transporte",
    "Suscripciones",
    "Tecnología",
    "Ropa y accesorios",
    "Salud",
    "Entretenimiento",
    "Mascotas",
    "Regalos y familia",
    "Otros",
)

# The partial unique index on (household_id, lower(name)) of app/models/categories.py.
_NAME_INDEX = "uq_categories_household_id_name"


async def seed_default_categories(db: AsyncSession, household_id: uuid.UUID) -> None:
    """Add the default list to a new household (flush only; the caller commits)."""
    # enumerate(..., start=1) ≈ Select((name, index) => ...) with the index starting at 1.
    for sort_order, name in enumerate(DEFAULT_CATEGORY_NAMES, start=1):
        db.add(Category(household_id=household_id, name=name, sort_order=sort_order))
    await db.flush()


def _not_deleted(household_id: uuid.UUID) -> ColumnElement[bool]:
    """The household's categories that aren't deleted, as a reusable WHERE condition."""
    # `&` is SQL AND here: SQLAlchemy overloads the operator (Python's `and` can't be overloaded).
    return (Category.household_id == household_id) & Category.deleted_at.is_(None)


async def list_categories(db: AsyncSession, household_id: uuid.UUID) -> list[Category]:
    """The household's categories in their shared order; `created_at` breaks ties."""
    result = await db.scalars(
        select(Category)
        .where(_not_deleted(household_id))
        .order_by(Category.sort_order, Category.created_at)
    )
    return list(result)


async def get_category(
    db: AsyncSession, household_id: uuid.UUID, category_id: uuid.UUID
) -> Category:
    category = await db.scalar(
        select(Category).where(Category.id == category_id, _not_deleted(household_id))
    )
    if category is None:
        raise ApiError(404, "not_found")
    return category


async def check_category(
    db: AsyncSession, household_id: uuid.UUID, category_id: uuid.UUID, *, field: str
) -> None:
    """A category id sent in the body (as `field`) must be one the household still has."""
    found = await db.scalar(
        select(Category.id).where(Category.id == category_id, _not_deleted(household_id))
    )
    if found is None:
        raise ApiError.invalid_field(field, "not_in_household")


async def names_by_id(db: AsyncSession, household_id: uuid.UUID) -> dict[uuid.UUID, str]:
    """Every category's name, deleted ones included: items keep showing the category they had."""
    result = await db.execute(
        select(Category.id, Category.name).where(Category.household_id == household_id)
    )
    return {category_id: name for category_id, name in result}


async def create_category(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, name: str
) -> Category:
    """Add a category at the end of the list."""
    # `func.max(...)` is SQL's MAX(); `coalesce(..., 0)` turns "no rows" (NULL) into 0.
    last = await db.scalar(
        select(func.coalesce(func.max(Category.sort_order), 0)).where(_not_deleted(household_id))
    )
    category = Category(
        household_id=household_id,
        created_by_user_id=user_id,
        name=name,
        sort_order=(last or 0) + 1,
    )
    db.add(category)
    await _commit(db)
    return category


async def rename_category(
    db: AsyncSession, household_id: uuid.UUID, category_id: uuid.UUID, name: str
) -> Category:
    category = await get_category(db, household_id, category_id)
    category.name = name
    await _commit(db)
    return category


async def reorder_categories(
    db: AsyncSession, household_id: uuid.UUID, ids: list[uuid.UUID]
) -> list[Category]:
    """Save a new order. `ids` must hold every category of the household exactly once; if the
    list changed meanwhile (the other person added or deleted one), 409 `category_order_outdated`
    and the UI reloads the list."""
    # FOR UPDATE: a category added at the same moment waits until this order is saved.
    result = await db.scalars(select(Category).where(_not_deleted(household_id)).with_for_update())
    # A dict comprehension builds {id: category} ≈ ToDictionary(c => c.Id).
    by_id = {category.id: category for category in result}
    # Same length and same set of ids: no id missing, repeated or unknown.
    if len(ids) != len(by_id) or set(ids) != set(by_id):
        raise ApiError(409, "category_order_outdated")
    for sort_order, category_id in enumerate(ids, start=1):
        by_id[category_id].sort_order = sort_order
    await db.commit()
    return [by_id[category_id] for category_id in ids]


async def delete_category(
    db: AsyncSession, household_id: uuid.UUID, category_id: uuid.UUID
) -> None:
    """Soft delete: the category leaves the pickers, and expenses, plans and recurring items that
    have it keep showing its name. Blocked while a fund covers it or a budget uses it:
    409 `category_in_use` with `details` = `{"funds": [names], "budgets": <count>}`."""
    category = await get_category(db, household_id, category_id)
    funds = await covering_funds(db, category)
    budgets = await budget_count(db, category)
    if funds or budgets:
        raise ApiError(409, "category_in_use", details={"funds": funds, "budgets": budgets})
    category.deleted_at = datetime.now(UTC)
    await db.commit()


async def covering_funds(db: AsyncSession, category: Category) -> list[str]:
    """Names of the active or future recurring expenses whose `covers_category_id` is this
    category (set-aside funds, DATA_MODEL §5.0), each once and in order."""
    this_month = await households.current_month(db, category.household_id)
    names = await db.scalars(
        select(RecurringExpense.name)
        .where(
            RecurringExpense.household_id == category.household_id,
            RecurringExpense.covers_category_id == category.id,
            RecurringExpense.deleted_at.is_(None),
            or_(RecurringExpense.end_month.is_(None), RecurringExpense.end_month >= this_month),
        )
        .order_by(func.lower(RecurringExpense.name), RecurringExpense.start_month)
    )
    # After an amount change set for a future month, the old row and the new one are both still
    # active or future. `dict.fromkeys` drops the repeats and keeps the order ≈ Distinct().
    return list(dict.fromkeys(names))


async def budget_count(db: AsyncSession, category: Category) -> int:
    """How many active or future budgets use this category. Budgets arrive in step 7."""
    return 0


async def _commit(db: AsyncSession) -> None:
    await commit_checking_name(db, index=_NAME_INDEX, code="category_name_taken")
