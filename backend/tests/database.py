"""A database of its own for the tests, next to the dev one: `<dev database name>_test`.

Rows that `pnpm dev` commits (your user, login attempts) used to be visible to the tests and
broke the ones that expect an empty database. `use_test_database()` runs from conftest.py before
the app is imported, so the app's engine (app/db.py) connects to the test database instead.
"""

import os
from pathlib import Path
from urllib.parse import SplitResult, urlsplit, urlunsplit

import psycopg
from alembic.config import Config
from psycopg import sql

from alembic import command
from app.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]


def use_test_database() -> None:
    dev_url = urlsplit(get_settings().database_url)
    test_name = dev_url.path.lstrip("/") + "_test"

    # Environment variables win over .env in pydantic-settings; clearing the cache makes the next
    # get_settings() read it, like rebuilding IOptions before the test host starts.
    os.environ["DATABASE_URL"] = urlunsplit(dev_url._replace(path=f"/{test_name}"))
    get_settings.cache_clear()

    _create_database_if_missing(dev_url, test_name)
    # Same migrations as dev and Neon, so the test schema can't drift from the real one.
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")


def _create_database_if_missing(dev_url: SplitResult, test_name: str) -> None:
    # CREATE DATABASE can't run inside a transaction, and needs a connection to another
    # database: the always-present `postgres` one. psycopg wants a plain postgresql:// URL.
    admin_url = urlunsplit(dev_url._replace(scheme="postgresql", path="/postgres"))
    with psycopg.connect(admin_url, autocommit=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (test_name,)
        ).fetchone()
        if exists is None:
            connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(test_name)))
