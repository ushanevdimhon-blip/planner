from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.modules.notifications.models import Notification, NotificationStatus
from app.modules.notifications.schemas import (
    MarkReadIn, MarkReadOut, NotificationOut, NotificationPage,
)
from app.modules.users.models import User


# создание для подписчиков
async def create_notification(db: AsyncSession, user_id: int, text: str) -> Notification:
    """Сохраняет готовый текст. Не коммитит: коммитит вызывающий (вместе со своей операцией)."""
    notification = Notification(user_id=user_id, text=text)
    db.add(notification)
    await db.flush()
    return notification


async def list_notifications(
    db: AsyncSession, user: User, *, limit: int, offset: int,
    status: NotificationStatus | None = None,
) -> NotificationPage:
    where = [Notification.user_id == user.id]
    if status is not None:
        where.append(Notification.status == status)

    total = await db.scalar(select(func.count()).select_from(Notification).where(*where))
    rows = (await db.scalars(
        select(Notification).where(*where)
        .order_by(Notification.created_at.desc(), Notification.id.desc())  # от новых к старым
        .limit(limit).offset(offset)
    )).all()
    return NotificationPage(
        items=[NotificationOut.model_validate(n) for n in rows],
        total=total or 0, limit=limit, offset=offset,
    )


async def unread_count(db: AsyncSession, user: User) -> int:
    return await db.scalar(
        select(func.count()).select_from(Notification).where(
            Notification.user_id == user.id, Notification.status == NotificationStatus.NEW,
        )
    ) or 0


async def mark_read(db: AsyncSession, user: User, data: MarkReadIn) -> MarkReadOut:
    where = [Notification.user_id == user.id, Notification.status == NotificationStatus.NEW]

    if data.ids is not None:
        ids = set(data.ids)
        owned = set(await db.scalars(
            select(Notification.id).where(Notification.user_id == user.id, Notification.id.in_(ids))
        ))
        if owned != ids:  # чужое или несуществующее: 404 и ничего не меняем
            raise NotFoundError("notification not found")
        where.append(Notification.id.in_(ids))

    result = await db.execute(
        update(Notification).where(*where)
        .values(status=NotificationStatus.READ)
        .returning(Notification.id)
        .execution_options(synchronize_session=False)
    )
    marked = len(result.all())
    return MarkReadOut(marked=marked, unread=await unread_count(db, user))
