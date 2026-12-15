"""Auth tables: households, users, passkeys, challenges, sessions, invites, recovery codes,
auth attempts (rate limiting).

Source of truth: docs/DATA_MODEL.md §4. Auth tables have no soft delete or audit columns
(those are for domain tables, DATA_MODEL §2).
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    LargeBinary,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# Postgres generates ids for auth rows; the database default keeps ids consistent even for
# rows created outside the app (seed script, psql).
UUID_DEFAULT = text("gen_random_uuid()")


class ChallengePurpose(enum.StrEnum):
    """Why a WebAuthn challenge was issued (Postgres enum `challenge_purpose`)."""

    REGISTER = "register"
    LOGIN = "login"
    REAUTH = "reauth"  # fresh passkey check inside a session, e.g. before new recovery codes


class Household(Base):
    __tablename__ = "households"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    name: Mapped[str] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(Text, server_default="America/Mexico_City")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        # The email is the WebAuthn user name; store it lowercase so lookups are exact.
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    household_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("households.id"), index=True)
    display_name: Mapped[str] = mapped_column(Text)
    email: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Passkey(Base):
    """A WebAuthn credential ("llave de acceso" in the UI)."""

    __tablename__ = "passkeys"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    credential_id: Mapped[bytes] = mapped_column(LargeBinary, unique=True)
    public_key: Mapped[bytes] = mapped_column(LargeBinary)
    sign_count: Mapped[int] = mapped_column(server_default="0")
    transports: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    device_label: Mapped[str | None] = mapped_column(Text)  # e.g. "iPhone"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuthChallenge(Base):
    """Stored in the DB because serverless functions keep no memory between requests."""

    __tablename__ = "auth_challenges"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    # NULL for a login challenge: the user isn't known until they pick a passkey.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # Unique: the browser's answer only carries the challenge, so step 2 finds the row by it.
    challenge: Mapped[bytes] = mapped_column(LargeBinary, unique=True)
    # Registering with an invite: the invite this challenge was issued for.
    invite_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("invites.id", ondelete="CASCADE"), index=True
    )
    purpose: Mapped[ChallengePurpose] = mapped_column(
        Enum(
            ChallengePurpose,
            name="challenge_purpose",
            # Store the enum's values ("register"), not its member names ("REGISTER").
            values_callable=lambda members: [member.value for member in members],
        )
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # now() + 5 minutes
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Session(Base):
    """A signed-in device. The cookie holds a random token; only its SHA-256 is stored."""

    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[bytes] = mapped_column(LargeBinary, unique=True)
    # The passkey this session signed in with: Mi cuenta tags it "Este dispositivo". NULL once
    # that passkey is deleted (the session itself stays valid).
    passkey_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("passkeys.id", ondelete="SET NULL"), index=True
    )
    user_agent: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # 60 days, sliding
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # When this session last passed a passkey check (login, registration or reauth). Sensitive
    # actions, like generating new recovery codes, need one in the last 5 minutes.
    reauthenticated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Invite(Base):
    """The only way to register. Single use; created by the seed/CLI script."""

    __tablename__ = "invites"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    household_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("households.id"), index=True)
    email: Mapped[str] = mapped_column(Text)
    # HMAC-SHA256 of the invite code with AUTH_CODE_SECRET (DATA_MODEL §4 auth rules).
    code_hash: Mapped[bytes] = mapped_column(LargeBinary, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))


class RecoveryCode(Base):
    __tablename__ = "recovery_codes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    code_hash: Mapped[bytes] = mapped_column(LargeBinary)  # HMAC-SHA256, like invites
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuthAttempt(Base):
    """One request to a rate-limited auth endpoint (login, register, recovery).

    Rate limits need shared memory and serverless functions have none, so attempts are rows:
    before each request we count this client's recent rows (app/services/rate_limits.py).
    """

    __tablename__ = "auth_attempts"
    __table_args__ = (
        # The count query filters by action + IP + time: one index serves it.
        Index("ix_auth_attempts_action_client_ip_created_at", "action", "client_ip", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=UUID_DEFAULT)
    action: Mapped[str] = mapped_column(Text)  # an AuthAction value, e.g. "login"
    client_ip: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
