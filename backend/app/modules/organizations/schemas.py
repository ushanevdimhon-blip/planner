"""Pydantic-схемы для API организаций."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _clean_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("name must not be blank")
    return v


def _clean_optional(v: str | None) -> str | None:
    """Strip для опциональных полей: пустая строка → None."""
    if v is None:
        return None
    v = v.strip()
    return v or None


class OrganizationCreate(BaseModel):
    """Схема создания организации (только для Заказчика)."""
    name: str = Field(min_length=1, max_length=200)
    address: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=20)
    email: str | None = Field(
        default=None,
        max_length=100,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ) 
    _strip_email = field_validator("email")(_clean_optional)

    _strip_name = field_validator("name")(_clean_name)
    _strip_address = field_validator("address")(_clean_optional)
    _strip_phone = field_validator("phone")(_clean_optional)

    model_config = ConfigDict(from_attributes=True)


class OrganizationOut(BaseModel):
    """Схема ответа организации."""
    id: int
    name: str
    address: str | None
    phone: str | None
    email: str | None

    model_config = ConfigDict(from_attributes=True)