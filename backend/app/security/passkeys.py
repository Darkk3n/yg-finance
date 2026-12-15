"""Passkeys (WebAuthn) through `py_webauthn`: the only module that talks to that library.

A passkey ceremony has two steps:
1. The server makes a random *challenge* and sends "options" (the challenge plus who we are).
2. The browser asks Face ID / Touch ID, the device signs the challenge with the passkey's private
   key, and the server verifies the answer (the *credential*) with the stored public key.

Everything here is pure (no database): the services store and look up challenges and passkeys.
Any malformed or failed answer raises `PasskeyError`, so callers handle one exception type.
"""

import uuid
from dataclasses import dataclass
from typing import Any

import webauthn
from webauthn.helpers import (
    base64url_to_bytes,
    generate_challenge,
    options_to_json_dict,
    parse_client_data_json,
    parse_registration_credential_json,
)
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from app.config import get_settings

RP_NAME = "Finanzas YG"  # shown by some passkey dialogs
TIMEOUT_MS = 5 * 60 * 1000  # how long the browser waits; challenges also expire in 5 minutes


class PasskeyError(Exception):
    """The browser's answer is malformed, doesn't match the challenge, or its signature fails."""


@dataclass(frozen=True)
class NewPasskey:
    credential_id: bytes
    public_key: bytes
    sign_count: int
    transports: list[str]


def new_challenge() -> bytes:
    return generate_challenge()  # 64 random bytes from `secrets`


def registration_options(
    *,
    challenge: bytes,
    user_handle: uuid.UUID,
    user_name: str,
    exclude_credential_ids: list[bytes] | None = None,
) -> dict[str, Any]:
    """Options for `navigator.credentials.create()`, as JSON for @simplewebauthn/browser."""
    settings = get_settings()
    options = webauthn.generate_registration_options(
        rp_id=settings.webauthn_rp_id,
        rp_name=RP_NAME,
        user_id=user_handle.bytes,
        user_name=user_name,  # the email: what the passkey list on the device shows
        user_display_name=user_name,
        challenge=challenge,
        timeout=TIMEOUT_MS,
        authenticator_selection=AuthenticatorSelectionCriteria(
            # Discoverable ("resident") key: login needs no email, the device lists its passkeys.
            resident_key=ResidentKeyRequirement.REQUIRED,
            user_verification=UserVerificationRequirement.REQUIRED,  # Face ID / Touch ID / PIN
        ),
        # Stops the same device from registering a second passkey for the same user.
        exclude_credentials=[
            PublicKeyCredentialDescriptor(id=credential_id)
            for credential_id in exclude_credential_ids or []
        ],
    )
    return options_to_json_dict(options)


def authentication_options(
    *, challenge: bytes, allow_credential_ids: list[bytes] | None = None
) -> dict[str, Any]:
    """Options for `navigator.credentials.get()`.

    Login sends no allow-list (any passkey for this site); reauth lists the signed-in user's
    passkeys, so the device only offers theirs.
    """
    options = webauthn.generate_authentication_options(
        rp_id=get_settings().webauthn_rp_id,
        challenge=challenge,
        timeout=TIMEOUT_MS,
        user_verification=UserVerificationRequirement.REQUIRED,
        allow_credentials=[
            PublicKeyCredentialDescriptor(id=credential_id)
            for credential_id in allow_credential_ids or []
        ],
    )
    return options_to_json_dict(options)


def challenge_of(credential: dict[str, Any]) -> bytes:
    """The challenge the browser signed, read from its answer (to find our stored copy)."""
    try:
        client_data = base64url_to_bytes(credential["response"]["clientDataJSON"])
        return parse_client_data_json(client_data).challenge
    except (KeyError, TypeError, ValueError, WebAuthnException) as error:
        raise PasskeyError("unreadable credential") from error


def credential_id_of(credential: dict[str, Any]) -> bytes:
    """Which passkey answered (to find its stored public key)."""
    try:
        return base64url_to_bytes(credential["rawId"])
    except (KeyError, TypeError, ValueError) as error:
        raise PasskeyError("unreadable credential") from error


def verify_registration(credential: dict[str, Any], expected_challenge: bytes) -> NewPasskey:
    settings = get_settings()
    try:
        parsed = parse_registration_credential_json(credential)
        verified = webauthn.verify_registration_response(
            credential=parsed,
            expected_challenge=expected_challenge,
            expected_rp_id=settings.webauthn_rp_id,
            expected_origin=settings.webauthn_origin,
            require_user_verification=True,
        )
    except (KeyError, TypeError, ValueError, WebAuthnException) as error:
        raise PasskeyError("registration failed") from error
    return NewPasskey(
        credential_id=verified.credential_id,
        public_key=verified.credential_public_key,
        sign_count=verified.sign_count,
        transports=[transport.value for transport in parsed.response.transports or []],
    )


def verify_authentication(
    credential: dict[str, Any],
    expected_challenge: bytes,
    public_key: bytes,
    sign_count: int,
) -> int:
    """Checks the signature; returns the passkey's new sign count."""
    settings = get_settings()
    try:
        verified = webauthn.verify_authentication_response(
            credential=credential,
            expected_challenge=expected_challenge,
            expected_rp_id=settings.webauthn_rp_id,
            expected_origin=settings.webauthn_origin,
            credential_public_key=public_key,
            credential_current_sign_count=sign_count,
            require_user_verification=True,
        )
    except (KeyError, TypeError, ValueError, WebAuthnException) as error:
        raise PasskeyError("authentication failed") from error
    return verified.new_sign_count
