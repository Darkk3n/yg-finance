"""Response bodies for the caller's household (Mi cuenta › Hogar)."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class MemberRead(BaseModel):
    id: uuid.UUID
    display_name: str
    email: str


class PendingInviteRead(BaseModel):
    """An unused invite. Past `expires_at` the UI shows "Invitación vencida"."""

    email: str
    expires_at: datetime


class HouseholdRead(BaseModel):
    id: uuid.UUID
    name: str
    members: list[MemberRead]
    pending_invites: list[PendingInviteRead]
