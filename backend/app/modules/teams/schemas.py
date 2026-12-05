from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TeamRole = Literal["teamlead", "student"]


def _clean_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("name must not be blank")
    return v


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    member_limit: int = Field(ge=1, le=100)

    _strip = field_validator("name")(_clean_name)


class TeamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    member_limit: int | None = Field(default=None, ge=1, le=100)

    @field_validator("name")
    @classmethod
    def _strip(cls, v):
        return None if v is None else _clean_name(v)

    @model_validator(mode="after")
    def _not_empty(self):
        if self.name is None and self.member_limit is None:
            raise ValueError("nothing to update")
        return self


class MemberAdd(BaseModel):
    user_id: int


class MemberRoleIn(BaseModel):
    role: TeamRole


class MemberOut(BaseModel):
    user_id: int
    last_name: str
    first_name: str
    middle_name: str | None = None
    role: str  # 'teamlead' | 'student'


class TeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    name: str
    member_limit: int
    members_count: int
    free_seats: int


class TeamDetailOut(TeamOut):
    members: list[MemberOut]