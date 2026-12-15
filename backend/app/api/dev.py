"""Local development only: sign in without a passkey (setting DEV_LOGIN, off by default).

Left out of the OpenAPI schema, so the generated frontend types never contain it.
When DEV_LOGIN is off, every route here answers exactly like an unknown URL (404 not_found).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import set_session_cookie
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.schemas.auth import Email, UserRead
from app.schemas.common import RequestModel
from app.services import dev


def require_dev_login() -> None:
    if not get_settings().dev_login:
        raise ApiError(404, "not_found")


# `dependencies=[...]` runs the check before every route of this router (like a filter
# attribute on a whole controller in ASP.NET), even though the routes don't use its result.
router = APIRouter(
    prefix="/dev",
    tags=["dev"],
    include_in_schema=False,
    dependencies=[Depends(require_dev_login)],
)


class DevSessionCreate(RequestModel):
    email: Email


@router.post("/sessions", status_code=201, response_model=UserRead)
async def create_dev_session(
    body: DevSessionCreate,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_session)],
    user_agent: Annotated[str | None, Header()] = None,
) -> UserRead:
    user, created = await dev.sign_in_as(db, body.email, user_agent)
    set_session_cookie(response, created.token)
    return UserRead.model_validate(user, from_attributes=True)
