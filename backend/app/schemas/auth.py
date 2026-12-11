"""Request and response bodies for invites, passkey challenges, registration and login."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.common import RequestModel

# Text fields: surrounding spaces removed, then length checked (length limits in UI_DESIGN).
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
DeviceLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
InviteToken = Annotated[str, StringConstraints(max_length=64)]

# The JSON @simplewebauthn/browser returns from startRegistration() / startAuthentication().
# Its inner structure is checked by py_webauthn, not here.
WebAuthnCredential = dict[str, Any]


class InviteRead(BaseModel):
    email: str
    household_name: str
    expires_at: datetime


# --- POST /api/auth/challenges ------------------------------------------------------------
# One endpoint, different bodies per `purpose`. A *discriminated union*: Pydantic reads
# `purpose` first and then validates the rest against the matching class.


class RegisterChallengeCreate(RequestModel):
    purpose: Literal["register"]
    invite_token: InviteToken


class LoginChallengeCreate(RequestModel):
    purpose: Literal["login"]


ChallengeCreate = Annotated[
    RegisterChallengeCreate | LoginChallengeCreate, Field(discriminator="purpose")
]


class ChallengeRead(BaseModel):
    # WebAuthn options for @simplewebauthn/browser (PublicKeyCredential*OptionsJSON).
    options: dict[str, Any]


# --- Registration and login ---------------------------------------------------------------


class UserCreate(RequestModel):
    """POST /api/users: accept an invite by registering a passkey."""

    invite_token: InviteToken
    display_name: DisplayName
    device_label: DeviceLabel | None = None  # e.g. "iPhone"; the frontend detects it
    credential: WebAuthnCredential


class SessionCreate(RequestModel):
    """POST /api/sessions: log in with a passkey."""

    credential: WebAuthnCredential


class UserRead(BaseModel):
    id: uuid.UUID
    display_name: str
    email: str
