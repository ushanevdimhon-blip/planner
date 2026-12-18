from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

AdminCreatableRole = Literal["organizer", "curator", "customer", "student"]


def _strip(v):
    return v.strip() if isinstance(v, str) else v


class OrganizationOut(BaseModel):
    id: int
    name: str


class ProfileOut(BaseModel):
    """Профиль: без пароля и его хэша."""
    id: int
    login: str
    last_name: str
    first_name: str
    middle_name: str | None
    phone: str | None
    email: str
    organization: OrganizationOut | None
    role: str        # код учётной роли: admin | organizer | curator | customer | student
    role_name: str   # название из справочника РОЛЬ («Куратор»)


class ProfileUpdate(BaseModel):
    """PATCH /users/me. Логин и роль менять нельзя: лишние поля игнорируются.
    middle_name и phone можно очистить, передав null."""
    last_name: str | None = Field(default=None, min_length=1, max_length=50)
    first_name: str | None = Field(default=None, min_length=1, max_length=50)
    middle_name: str | None = Field(default=None, max_length=50)
    phone: str | None = Field(default=None, max_length=20)
    email: str | None = Field(default=None, min_length=3, max_length=100, pattern=EMAIL_PATTERN)
    organization_id: int | None = None

    @field_validator("last_name", "first_name", "email", "organization_id")
    @classmethod
    def _not_null(cls, v):
        if v is None:
            raise ValueError("field cannot be null")
        return _strip(v)

    @field_validator("middle_name", "phone")
    @classmethod
    def _blank_to_null(cls, v):
        v = _strip(v)
        return v or None

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.model_fields_set:
            raise ValueError("nothing to update")
        return self


class AdminUserCreate(BaseModel):
    role: AdminCreatableRole
    login: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)  # начальный пароль, пользователь меняет его сам
    last_name: str = Field(min_length=1, max_length=50)
    first_name: str = Field(min_length=1, max_length=50)
    middle_name: str | None = Field(default=None, max_length=50)
    phone: str | None = Field(default=None, max_length=20)
    email: str = Field(min_length=3, max_length=100, pattern=EMAIL_PATTERN)
    organization_id: int

    @field_validator("login", "last_name", "first_name", "email")
    @classmethod
    def _strip_required(cls, v):
        return _strip(v)


class CuratorOut(BaseModel):
    id: int
    last_name: str
    first_name: str
    middle_name: str | None
