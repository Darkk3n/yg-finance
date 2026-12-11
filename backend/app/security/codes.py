"""One-time codes: invite tokens and (in step 2e) recovery codes.

Only an HMAC of each code is stored (DATA_MODEL §4): even with a copy of the database, nobody
can turn the stored hashes back into codes without AUTH_CODE_SECRET, which lives only in env vars.
"""

import hashlib
import hmac
import secrets

from app.config import get_settings


def normalize_code(code: str) -> str:
    """Lowercase and drop dashes and spaces, so "ABCD-1234" and "abcd 1234" match."""
    return code.strip().lower().replace("-", "").replace(" ", "")


def hash_code(code: str) -> bytes:
    """HMAC-SHA256 of the normalized code, keyed with AUTH_CODE_SECRET."""
    key = get_settings().auth_code_secret.encode()
    return hmac.new(key, normalize_code(code).encode(), hashlib.sha256).digest()


def new_invite_token() -> str:
    """128 random bits as 32 lowercase hex characters, safe to put in a URL."""
    return secrets.token_hex(16)
