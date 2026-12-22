"""
Модули публикуют события, подписчики (например, notifications) на них реагируют.
Обработчики работают В ТОЙ ЖЕ транзакции, что и действие: уведомление и действие
сохраняются или откатываются вместе. Каждый обработчик выполняется в SAVEPOINT:
его ошибка логируется и откатывает только его собственные записи, основная операция
не ломается. Обработчик не должен вызывать commit.
"""
import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

Handler = Callable[[AsyncSession, Any], Awaitable[None]]
_handlers: dict[type, list[Handler]] = defaultdict(list)
E_ = TypeVar("E_")


def subscribe(event_type: type) -> Callable[[Handler], Handler]:
    def decorator(handler: Handler) -> Handler:
        if handler not in _handlers[event_type]:  # повторный импорт модуля не дублирует подписку
            _handlers[event_type].append(handler)
        return handler
    return decorator


async def publish(db: AsyncSession, event: object) -> None:
    for handler in list(_handlers.get(type(event), ())):
        try:
            async with db.begin_nested():
                await handler(db, event)
        except Exception:
            logger.exception("event handler %s failed for %s", handler.__qualname__, type(event).__name__)


# ------------------------------------------------------------------ события

@dataclass(frozen=True)
class ProtocolCreated:
    protocol_id: int
    team_id: int
    topic: str
    participant_ids: tuple[int, ...]
    actor_id: int


@dataclass(frozen=True)
class TaskAssigned:
    task_id: int
    task_name: str
    assignee_id: int
    actor_id: int
    protocol_id: int | None = None


@dataclass(frozen=True)
class MemberAdded:
    team_id: int
    team_name: str
    user_id: int
    actor_id: int


@dataclass(frozen=True)
class MemberRemoved:
    team_id: int
    team_name: str
    user_id: int
    actor_id: int


@dataclass(frozen=True)
class RoleChanged:
    team_id: int
    team_name: str
    user_id: int
    new_role: str
    actor_id: int | None = None


@dataclass(frozen=True)
class CurationAssigned:
    project_id: int
    project_name: str
    user_id: int
    actor_id: int | None = None


@dataclass(frozen=True)
class TasksMovedToSprint:
    sprint_id: int
    team_id: int
    sprint_name: str
    items: tuple[tuple[int | None, str], ...]   # (assignee_id, task_name)
    actor_id: int