"""Request and response bodies for the signed-in user's own resources (`/api/me/...`)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.auth import DeviceLabel, DisplayName, WebAuthnCredential
from app.schemas.common import RequestModel, UpdateModel


class MeUpdate(UpdateModel):
    """PATCH /api/me. The email can't change: it is the passkeys' user name."""

    display_name: DisplayName | None = None


class PasskeyRead(BaseModel):
    id: uuid.UUID
    device_label: str | None
    created_at: datetime
    last_used_at: datetime | None
    # The passkey this session signed in with ("Este dispositivo" in Mi cuenta).
    is_current: bool


class PasskeyList(BaseModel):
    items: list[PasskeyRead]


class PasskeyCreate(RequestModel):
    """POST /api/me/passkeys: the answer to a `register` challenge sent with no invite or code."""

    device_label: DeviceLabel | None = None
    credential: WebAuthnCredential


class PasskeyUpdate(UpdateModel):
    device_label: DeviceLabel | None = None
