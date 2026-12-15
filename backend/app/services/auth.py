"""Passkey flows: register with an invite, log in, log out, recover access with a recovery code,
add a passkey while signed in, re-authenticate, and generate new recovery codes (API.md §4 auth
flows).

Each flow has two requests. Step 1 stores a random challenge and returns WebAuthn options;
step 2 receives the browser's signed answer, finds the stored challenge, verifies the answer and
signs the user in. Challenges live in the database because serverless functions keep no memory
between requests (DATA_MODEL §4).

Unlike the other services, these functions commit: each flow is one complete unit of work.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ApiError
from app.models import AuthChallenge, ChallengePurpose, Household, Invite, Passkey, Session, User
from app.security import passkeys
from app.security.passkeys import PasskeyError
from app.services import invites, recovery_codes, sessions

CHALLENGE_LIFETIME = timedelta(minutes=5)
# How long a passkey check counts as "fresh" for sensitive actions (new recovery codes).
REAUTH_LIFETIME = timedelta(minutes=5)
# Used and expired challenges are deleted once they are this old (housekeeping, no cron needed).
CHALLENGE_RETENTION = timedelta(days=1)


@dataclass(frozen=True)
class InviteInfo:
    invite: Invite
    household: Household


@dataclass(frozen=True)
class SignedIn:
    user: User
    token: str  # for the session cookie


@dataclass(frozen=True)
class Recovered:
    signed_in: SignedIn
    recovery_codes_remaining: int


def _now() -> datetime:
    return datetime.now(UTC)


def _passkey_invalid() -> ApiError:
    # One code for every failure (unknown challenge, wrong signature...): the UI shows a single
    # "try again" message, and details would only help an attacker.
    return ApiError(422, "passkey_invalid")


async def _store_passkey(
    db: AsyncSession,
    user_id: uuid.UUID,
    new_passkey: passkeys.NewPasskey,
    device_label: str | None,
    now: datetime,
) -> Passkey:
    passkey = Passkey(
        user_id=user_id,
        credential_id=new_passkey.credential_id,
        public_key=new_passkey.public_key,
        sign_count=new_passkey.sign_count,
        transports=new_passkey.transports,
        device_label=device_label,
        last_used_at=now,
    )
    db.add(passkey)
    await db.flush()  # sends the INSERT, so the database-generated `passkey.id` is known
    return passkey


# --- Invites ------------------------------------------------------------------------------


async def get_invite_info(db: AsyncSession, token: str) -> InviteInfo:
    invite = await invites.find_usable_invite(db, token)
    household = await db.get_one(Household, invite.household_id)
    return InviteInfo(invite=invite, household=household)


# --- Challenges (step 1) ------------------------------------------------------------------


async def _store_challenge(
    db: AsyncSession,
    purpose: ChallengePurpose,
    *,
    invite_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
) -> bytes:
    now = _now()
    await db.execute(
        delete(AuthChallenge).where(AuthChallenge.expires_at < now - CHALLENGE_RETENTION)
    )
    challenge = passkeys.new_challenge()
    db.add(
        AuthChallenge(
            challenge=challenge,
            purpose=purpose,
            invite_id=invite_id,
            user_id=user_id,
            expires_at=now + CHALLENGE_LIFETIME,
        )
    )
    await db.commit()
    return challenge


async def start_invite_registration(db: AsyncSession, invite_token: str) -> dict[str, Any]:
    invite = await invites.find_usable_invite(db, invite_token)
    challenge = await _store_challenge(db, ChallengePurpose.REGISTER, invite_id=invite.id)
    return passkeys.registration_options(
        challenge=challenge,
        user_handle=invites.user_id_for_invite(invite.id),
        user_name=invite.email,
    )


async def start_login(db: AsyncSession) -> dict[str, Any]:
    challenge = await _store_challenge(db, ChallengePurpose.LOGIN)
    return passkeys.authentication_options(challenge=challenge)


async def _credential_ids(db: AsyncSession, user_id: uuid.UUID) -> list[bytes]:
    result = await db.scalars(select(Passkey.credential_id).where(Passkey.user_id == user_id))
    return list(result)


async def start_recovery(db: AsyncSession, email: str, recovery_code: str) -> dict[str, Any]:
    """Check the code (without using it up) and issue a register challenge for its user."""
    match = await recovery_codes.find_usable_code(db, email, recovery_code)
    user = match.user
    challenge = await _store_challenge(db, ChallengePurpose.REGISTER, user_id=user.id)
    return passkeys.registration_options(
        challenge=challenge,
        user_handle=user.id,
        user_name=user.email,
        # A device that still has one of this user's passkeys refuses to make a second one.
        exclude_credential_ids=await _credential_ids(db, user.id),
    )


async def start_add_passkey(db: AsyncSession, user: User) -> dict[str, Any]:
    """Register one more passkey for the signed-in user (e.g. on a new device)."""
    challenge = await _store_challenge(db, ChallengePurpose.REGISTER, user_id=user.id)
    return passkeys.registration_options(
        challenge=challenge,
        user_handle=user.id,  # the same handle as their other passkeys
        user_name=user.email,
        exclude_credential_ids=await _credential_ids(db, user.id),
    )


async def start_reauth(db: AsyncSession, user: User) -> dict[str, Any]:
    challenge = await _store_challenge(db, ChallengePurpose.REAUTH, user_id=user.id)
    return passkeys.authentication_options(
        challenge=challenge, allow_credential_ids=await _credential_ids(db, user.id)
    )


# --- Answers (step 2) ---------------------------------------------------------------------


async def _use_challenge(
    db: AsyncSession, credential: dict[str, Any], purpose: ChallengePurpose
) -> AuthChallenge:
    """Find the stored challenge the browser signed and mark it used.

    It is committed as used *before* the signature is checked: one attempt per challenge, so a
    captured answer can't be replayed and a failed one can't be retried.
    """
    try:
        value = passkeys.challenge_of(credential)
    except PasskeyError as error:
        raise _passkey_invalid() from error
    now = _now()
    challenge = await db.scalar(
        select(AuthChallenge)
        .where(
            AuthChallenge.challenge == value,
            AuthChallenge.purpose == purpose,
            AuthChallenge.used_at.is_(None),
            AuthChallenge.expires_at > now,
        )
        .with_for_update()
    )
    if challenge is None:
        raise _passkey_invalid()
    challenge.used_at = now
    await db.commit()
    return challenge


async def register_with_invite(
    db: AsyncSession,
    *,
    invite_token: str,
    display_name: str,
    device_label: str | None,
    credential: dict[str, Any],
    user_agent: str | None,
) -> SignedIn:
    """Create the user, their first passkey and a session, and use up the invite."""
    challenge = await _use_challenge(db, credential, ChallengePurpose.REGISTER)
    invite = await invites.find_usable_invite(db, invite_token, for_update=True)
    if challenge.invite_id != invite.id:
        raise _passkey_invalid()
    try:
        new_passkey = passkeys.verify_registration(credential, challenge.challenge)
    except PasskeyError as error:
        raise _passkey_invalid() from error

    now = _now()
    user = User(
        id=invites.user_id_for_invite(invite.id),  # the user handle the passkey was created with
        household_id=invite.household_id,
        display_name=display_name,
        email=invite.email,
    )
    db.add(user)
    await db.flush()  # the user row must exist before rows that reference it
    passkey = await _store_passkey(db, user.id, new_passkey, device_label, now)
    invite.used_at = now
    invite.used_by_user_id = user.id
    created = await sessions.create_session(db, user.id, user_agent, passkey_id=passkey.id)
    await db.commit()  # user, passkey, invite and session together, or nothing
    return SignedIn(user=user, token=created.token)


async def log_in(
    db: AsyncSession,
    *,
    credential: dict[str, Any],
    user_agent: str | None,
) -> SignedIn:
    challenge = await _use_challenge(db, credential, ChallengePurpose.LOGIN)
    try:
        credential_id = passkeys.credential_id_of(credential)
    except PasskeyError as error:
        raise _passkey_invalid() from error
    passkey = await db.scalar(select(Passkey).where(Passkey.credential_id == credential_id))
    if passkey is None:  # e.g. a passkey deleted in Mi cuenta but still saved on a device
        raise _passkey_invalid()
    try:
        new_sign_count = passkeys.verify_authentication(
            credential, challenge.challenge, passkey.public_key, passkey.sign_count
        )
    except PasskeyError as error:
        raise _passkey_invalid() from error

    passkey.sign_count = new_sign_count
    passkey.last_used_at = _now()
    user = await db.get_one(User, passkey.user_id)
    created = await sessions.create_session(db, user.id, user_agent, passkey_id=passkey.id)
    await db.commit()
    return SignedIn(user=user, token=created.token)


async def recover(
    db: AsyncSession,
    *,
    email: str,
    recovery_code: str,
    device_label: str | None,
    credential: dict[str, Any],
    user_agent: str | None,
) -> Recovered:
    """Register a new passkey with a recovery code; the code is used up only if this succeeds."""
    challenge = await _use_challenge(db, credential, ChallengePurpose.REGISTER)
    match = await recovery_codes.find_usable_code(db, email, recovery_code, for_update=True)
    # The challenge must be the one issued for this user (an invite challenge has no user_id).
    if challenge.user_id != match.user.id:
        raise _passkey_invalid()
    try:
        new_passkey = passkeys.verify_registration(credential, challenge.challenge)
    except PasskeyError as error:
        raise _passkey_invalid() from error

    now = _now()
    passkey = await _store_passkey(db, match.user.id, new_passkey, device_label, now)
    await recovery_codes.mark_used(db, match.code, now)
    created = await sessions.create_session(db, match.user.id, user_agent, passkey_id=passkey.id)
    remaining = await recovery_codes.count_remaining(db, match.user.id)
    await db.commit()  # passkey, used code and session together, or nothing
    return Recovered(
        signed_in=SignedIn(user=match.user, token=created.token),
        recovery_codes_remaining=remaining,
    )


async def add_passkey(
    db: AsyncSession,
    session: Session,
    *,
    device_label: str | None,
    credential: dict[str, Any],
) -> Passkey:
    """Store one more passkey for the signed-in user (the answer to `start_add_passkey`)."""
    challenge = await _use_challenge(db, credential, ChallengePurpose.REGISTER)
    # Only a challenge issued to this user while signed in: not an invite's, not another user's.
    if challenge.user_id != session.user_id or challenge.invite_id is not None:
        raise _passkey_invalid()
    try:
        new_passkey = passkeys.verify_registration(credential, challenge.challenge)
    except PasskeyError as error:
        raise _passkey_invalid() from error

    passkey = await _store_passkey(db, session.user_id, new_passkey, device_label, _now())
    # It was created on the device this session runs on (which may have signed in with another
    # device's passkey, e.g. the phone through a QR code): it is now "Este dispositivo".
    session.passkey_id = passkey.id
    await db.commit()
    return passkey


async def reauthenticate(db: AsyncSession, session: Session, credential: dict[str, Any]) -> None:
    """A fresh passkey check inside a session: stores the proof on the session."""
    challenge = await _use_challenge(db, credential, ChallengePurpose.REAUTH)
    if challenge.user_id != session.user_id:
        raise _passkey_invalid()
    try:
        credential_id = passkeys.credential_id_of(credential)
    except PasskeyError as error:
        raise _passkey_invalid() from error
    passkey = await db.scalar(
        select(Passkey).where(
            Passkey.credential_id == credential_id, Passkey.user_id == session.user_id
        )
    )
    if passkey is None:
        raise _passkey_invalid()
    try:
        new_sign_count = passkeys.verify_authentication(
            credential, challenge.challenge, passkey.public_key, passkey.sign_count
        )
    except PasskeyError as error:
        raise _passkey_invalid() from error

    now = _now()
    passkey.sign_count = new_sign_count
    passkey.last_used_at = now
    session.reauthenticated_at = now
    await db.commit()


async def generate_recovery_codes(db: AsyncSession, session: Session) -> list[str]:
    """Replace the user's recovery codes. Needs a passkey check in the last REAUTH_LIFETIME.

    Login and registration count as one, so right after registering the frontend can ask for the
    first set without another Face ID prompt. The proof is used up here: one set per check.
    """
    checked_at = session.reauthenticated_at
    if checked_at is None or checked_at <= _now() - REAUTH_LIFETIME:
        raise ApiError(403, "reauth_required")
    codes = await recovery_codes.replace_codes(db, session.user_id)
    session.reauthenticated_at = None
    await db.commit()
    return codes


async def log_out(db: AsyncSession, session: Session) -> None:
    await sessions.revoke_session(db, session)
    await db.commit()
