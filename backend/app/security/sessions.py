"""Session tokens: the random value in the session cookie.

The database stores only the SHA-256 of the token (DATA_MODEL §4), so a copy of the `sessions`
table can't be used to sign in. A plain hash is enough here (unlike invite and recovery codes,
which use an HMAC with a secret): the token has 256 random bits, so guessing it from the hash
is impossible, while short human-typed codes could be brute-forced without the secret.
"""

import hashlib
import secrets


def new_session_token() -> str:
    """256 random bits, URL-safe base64 (43 characters)."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()
