"""Categories (DATA_MODEL §5.3)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category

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


async def seed_default_categories(db: AsyncSession, household_id: uuid.UUID) -> None:
    """Add the default list to a new household (flush only; the caller commits)."""
    # enumerate(..., start=1) ≈ Select((name, index) => ...) with the index starting at 1.
    for sort_order, name in enumerate(DEFAULT_CATEGORY_NAMES, start=1):
        db.add(Category(household_id=household_id, name=name, sort_order=sort_order))
    await db.flush()
