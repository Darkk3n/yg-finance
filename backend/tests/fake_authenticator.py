"""A software passkey for tests: does what Face ID + the browser do, with a key kept in memory.

It builds the same JSON that @simplewebauthn/browser sends, so the API is tested with real
WebAuthn verification (signatures, challenge, origin and RP id checks), not with mocks.
"""

import hashlib
import json
import os
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from webauthn.helpers import bytes_to_base64url, encode_cbor

from app.config import get_settings

# Authenticator data flags (WebAuthn spec §6.1).
USER_PRESENT = 0x01
USER_VERIFIED = 0x04  # Face ID / Touch ID passed
ATTESTED_CREDENTIAL_DATA = 0x40  # a new public key is included (registration only)


class FakeAuthenticator:
    def __init__(self) -> None:
        self.private_key = ec.generate_private_key(ec.SECP256R1())
        self.credential_id = os.urandom(16)
        self.sign_count = 0
        self.user_handle: str | None = None  # base64url, remembered from registration

    def _client_data(self, ceremony: str, challenge: str, origin: str | None = None) -> bytes:
        return json.dumps(
            {
                "type": ceremony,
                "challenge": challenge,  # already base64url in the options
                "origin": origin or get_settings().webauthn_origin,
                "crossOrigin": False,
            }
        ).encode()

    def _auth_data(self, flags: int, extra: bytes = b"") -> bytes:
        rp_id_hash = hashlib.sha256(get_settings().webauthn_rp_id.encode()).digest()
        return rp_id_hash + bytes([flags]) + self.sign_count.to_bytes(4, "big") + extra

    def _cose_public_key(self) -> bytes:
        numbers = self.private_key.public_key().public_numbers()
        return encode_cbor(
            {
                1: 2,  # key type: EC2
                3: -7,  # algorithm: ES256
                -1: 1,  # curve: P-256
                -2: numbers.x.to_bytes(32, "big"),
                -3: numbers.y.to_bytes(32, "big"),
            }
        )

    def create(self, options: dict[str, Any], origin: str | None = None) -> dict[str, Any]:
        """Answer to registration options (navigator.credentials.create)."""
        self.user_handle = options["user"]["id"]
        attested = (
            bytes(16)  # AAGUID: all zeros, "unknown authenticator"
            + len(self.credential_id).to_bytes(2, "big")
            + self.credential_id
            + self._cose_public_key()
        )
        auth_data = self._auth_data(
            USER_PRESENT | USER_VERIFIED | ATTESTED_CREDENTIAL_DATA, attested
        )
        attestation = encode_cbor({"fmt": "none", "attStmt": {}, "authData": auth_data})
        credential_id = bytes_to_base64url(self.credential_id)
        client_data = self._client_data("webauthn.create", options["challenge"], origin)
        return {
            "id": credential_id,
            "rawId": credential_id,
            "type": "public-key",
            "response": {
                "clientDataJSON": bytes_to_base64url(client_data),
                "attestationObject": bytes_to_base64url(attestation),
                "transports": ["internal", "hybrid"],
            },
            "clientExtensionResults": {},
        }

    def get(self, options: dict[str, Any]) -> dict[str, Any]:
        """Answer to authentication options (navigator.credentials.get)."""
        self.sign_count += 1
        auth_data = self._auth_data(USER_PRESENT | USER_VERIFIED)
        client_data = self._client_data("webauthn.get", options["challenge"])
        # The authenticator signs authenticatorData + SHA-256(clientDataJSON).
        signature = self.private_key.sign(
            auth_data + hashlib.sha256(client_data).digest(), ec.ECDSA(hashes.SHA256())
        )
        credential_id = bytes_to_base64url(self.credential_id)
        return {
            "id": credential_id,
            "rawId": credential_id,
            "type": "public-key",
            "response": {
                "clientDataJSON": bytes_to_base64url(client_data),
                "authenticatorData": bytes_to_base64url(auth_data),
                "signature": bytes_to_base64url(signature),
                "userHandle": self.user_handle,
            },
            "clientExtensionResults": {},
        }
