from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, DbSession
from app.modules.notifications import service
from app.modules.notifications.models import NotificationStatus
from app.modules.notifications.schemas import (
    MarkReadIn, MarkReadOut, NotificationPage, UnreadCount,
)

# Уведомления личные: прав по ролям нет, каждый видит только свои (чужие не найдены).
router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationPage)
async def list_notifications(
    user: CurrentUser, db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: NotificationStatus | None = None,
):
    return await service.list_notifications(db, user, limit=limit, offset=offset, status=status)


@router.get("/unread-count", response_model=UnreadCount)
async def get_unread_count(user: CurrentUser, db: DbSession):
    return UnreadCount(count=await service.unread_count(db, user))


@router.post("/read", response_model=MarkReadOut)
async def mark_read(data: MarkReadIn, user: CurrentUser, db: DbSession):
    out = await service.mark_read(db, user, data)
    await db.commit()
    return out
