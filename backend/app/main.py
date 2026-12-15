"""FastAPI application entry point (`fastapi dev app/main.py` locally)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.config import get_settings
from app.db import engine
from app.errors import register_error_handlers


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Code before `yield` runs at startup, code after it at shutdown.
    yield
    await engine.dispose()


app = FastAPI(
    title="Finanzas YG API",
    lifespan=lifespan,
    # Keep the docs under /api too, so they go through the same routing as the API on Vercel.
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)

# Read the settings now, so a bad configuration (e.g. DEV_LOGIN outside localhost) stops the app
# at startup instead of failing on the first request.
get_settings()

register_error_handlers(app)
app.include_router(api_router)
