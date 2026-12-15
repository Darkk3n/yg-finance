"""Request and response bodies for invites, passkey challenges, registration, login, recovery
and reauth."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.schemas.common import RequestModel

# Text fields: surrounding spaces removed, then length checked (length limits in UI_DESIGN).
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
DeviceLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
InviteToken = Annotated[str, StringConstraints(max_length=64)]
# Not validated as an email: a malformed one simply matches no user (`invalid_recovery_code`).
Email = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=254)]
# "abcd-2345", typed by hand; case, spaces and dashes are ignored when it is checked.
RecoveryCodeText = Annotated[str, StringConstraints(min_length=1, max_length=20)]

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


# The three ways to register a passkey; `RegisterChallengeCreate.flow` says which one was sent.
RegisterFlow = Literal["invite", "recovery", "add_passkey"]


class RegisterChallengeCreate(RequestModel):
    """Register a passkey with an invite (`invite_token`), with a recovery code (`email` +
    `recovery_code`), or, with none of them, as one more passkey of the signed-in user."""

    purpose: Literal["register"]
    invite_token: InviteToken | None = None
    email: Email | None = None
    recovery_code: RecoveryCodeText | None = None

    # Runs after the fields are validated: cross-field rules (like IValidatableObject.Validate).
    # A ValueError raised here becomes a 422 `validation_error` with code "value_error".
    @model_validator(mode="after")
    def check_one_way_to_register(self) -> Self:
        has_invite = self.invite_token is not None
        has_email = self.email is not None
        has_code = self.recovery_code is not None
        if has_invite and not has_email and not has_code:
            return self
        if has_email and has_code and not has_invite:
            return self
        if not has_invite and not has_email and not has_code:
            return self
        raise ValueError("send invite_token, or email and recovery_code, or none of them")

    @property
    def flow(self) -> RegisterFlow:
        if self.invite_token is not None:
            return "invite"
        if self.email is not None:
            return "recovery"
        return "add_passkey"


class LoginChallengeCreate(RequestModel):
    purpose: Literal["login"]


class ReauthChallengeCreate(RequestModel):
    """A fresh passkey check inside a session (needs the session cookie)."""

    purpose: Literal["reauth"]


ChallengeCreate = Annotated[
    RegisterChallengeCreate | LoginChallengeCreate | ReauthChallengeCreate,
    Field(discriminator="purpose"),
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


# --- Recovery and reauth ------------------------------------------------------------------


class RecoveryCreate(RequestModel):
    """POST /api/recoveries: register a new passkey with a recovery code."""

    email: Email
    recovery_code: RecoveryCodeText
    device_label: DeviceLabel | None = None
    credential: WebAuthnCredential


class RecoveryRead(UserRead):
    """The user (inherits UserRead's fields) plus how many recovery codes are left."""

    recovery_codes_remaining: int


class ReauthCreate(RequestModel):
    """POST /api/auth/reauth: the answer to a `reauth` challenge."""

    credential: WebAuthnCredential


class RecoveryCodesRead(BaseModel):
    """GET /api/me/recovery-codes: only the count; the codes are never shown again."""

    remaining: int


class NewRecoveryCodesRead(BaseModel):
    """POST /api/me/recovery-codes: the only time the codes are returned."""

    codes: list[str]
