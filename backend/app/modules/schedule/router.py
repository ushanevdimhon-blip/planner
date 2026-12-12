from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import DbSession
from app.core.permissions import Action, require
from app.modules.schedule import service
from app.modules.schedule.schemas import ScheduleOut, SlotsUpdate, SlotsUpdateOut
from app.modules.users.models import User

router = APIRouter(tags=["schedule"])

# Расписание общее для всех, кроме Администратора: действия глобальные, контекста объекта нет
Viewer = Annotated[User, Depends(require(Action.SCHEDULE_VIEW))]
Marker = Annotated[User, Depends(require(Action.SCHEDULE_MARK_OWN))]


@router.get("/schedule", response_model=ScheduleOut)
async def get_schedule(
    _: Viewer,
    db: DbSession,
    week: Annotated[date | None, Query(description="Любая дата недели; по умолчанию текущая неделя")] = None,
):
    return await service.get_matrix(db, week)


@router.put("/schedule/slots", response_model=SlotsUpdateOut)
async def update_slots(data: SlotsUpdate, user: Marker, db: DbSession):
    result = await service.update_slots(db, user, data.slots)
    await db.commit()
    return result
