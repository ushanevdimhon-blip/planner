from datetime import date, datetime

from pydantic import BaseModel, Field, NaiveDatetime, field_validator

MAX_SLOTS_PER_REQUEST = 200


class SlotIn(BaseModel):
    """Один час. start: локальное время без часового пояса, строго начало часа."""
    start: NaiveDatetime
    free: bool

    @field_validator("start")
    @classmethod
    def _whole_hour(cls, v: datetime) -> datetime:
        if v.minute or v.second or v.microsecond:
            raise ValueError("start must be at the beginning of an hour")
        return v


class SlotsUpdate(BaseModel):
    slots: list[SlotIn] = Field(min_length=1, max_length=MAX_SLOTS_PER_REQUEST)


class SlotsUpdateOut(BaseModel):
    marked: int    # сколько часов реально добавлено (повторная отметка не считается)
    unmarked: int  # сколько часов реально снято


class ParticipantOut(BaseModel):
    """Только ФИО, проекты и свободные часы: контактов и логина здесь нет."""
    user_id: int
    last_name: str
    first_name: str
    middle_name: str | None
    projects: list[str]
    pinned: bool           # Кураторы и Заказчики: закреплены сверху
    slots: list[datetime]  # начала свободных часов выбранной недели


class ScheduleOut(BaseModel):
    week_start: date       # понедельник
    days: list[date]       # 7 дат недели
    participants: list[ParticipantOut]
