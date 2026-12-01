from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class InviteLinkOut(BaseModel):
    token: str
    path: str
    created_at: datetime
    expires_at: datetime
    member_limit: int
    members_count: int
    free_seats: int


class InviteState(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    FULL = "full"


class InvitePreviewOut(BaseModel):
    """Публичные данные по ссылке: без контактов и списка участников."""
    state: InviteState
    team_name: str
    project_name: str
    curator_name: str | None
    members_count: int
    member_limit: int


class InviteRegisterIn(BaseModel):
    last_name: str = Field(min_length=1, max_length=50)
    first_name: str = Field(min_length=1, max_length=50)
    middle_name: str | None = Field(default=None, max_length=50)
    phone: str | None = Field(default=None, max_length=20)
    email: str = Field(min_length=3, max_length=100, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    organization_id: int
    login: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)


class AcceptOut(BaseModel):
    team_id: int
    project_id: int
    role: str
