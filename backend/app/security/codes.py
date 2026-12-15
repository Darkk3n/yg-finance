"""One-time codes: invite tokens and recovery codes.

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


# Lowercase letters and digits without look-alikes (0 o 1 l i), so a code copied by hand from paper
# can't be misread: 31 symbols, so 8 characters give about 40 random bits.
RECOVERY_CODE_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"
RECOVERY_CODE_LENGTH = 8


def new_recovery_code() -> str:
    """8 random characters shown as "xxxx-xxxx"."""
    # `secrets.choice`, never `random.choice`: `random` is predictable (not for security).
    chars = "".join(secrets.choice(RECOVERY_CODE_ALPHABET) for _ in range(RECOVERY_CODE_LENGTH))
    return f"{chars[:4]}-{chars[4:]}"


def code_matches(code: str, code_hash: bytes) -> bool:
    """Constant-time comparison: how long it takes doesn't reveal how many bytes matched."""
    return hmac.compare_digest(hash_code(code), code_hash)
