"""Менеджер WebSocket-комнат (общий для уведомлений и канбана).

Комнаты: user:{id} (личные уведомления), team:{id} (события доски команды).
Менеджер хранит соединения в памяти процесса. Для нескольких воркеров uvicorn
нужен внешний брокер (Redis pub/sub): интерфейс send_to_room при этом не меняется.
"""
import asyncio
import logging
from collections import defaultdict

from fastapi import WebSocket
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._rooms_of: dict[WebSocket, set[str]] = defaultdict(set)

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()

    def join(self, ws: WebSocket, room: str) -> None:
        self._rooms[room].add(ws)
        self._rooms_of[ws].add(room)

    def leave(self, ws: WebSocket, room: str) -> None:
        self._rooms[room].discard(ws)
        if not self._rooms[room]:
            del self._rooms[room]
        self._rooms_of[ws].discard(room)

    def rooms_of(self, ws: WebSocket) -> set[str]:
        return set(self._rooms_of.get(ws, ()))

    def disconnect(self, ws: WebSocket) -> None:
        for room in list(self._rooms_of.pop(ws, ())):
            self._rooms[room].discard(ws)
            if not self._rooms[room]:
                del self._rooms[room]

    async def send_to_room(self, room: str, message: dict) -> None:
        for ws in list(self._rooms.get(room, ())):
            try:
                await ws.send_json(message)
            except Exception:  # соединение умерло: убираем, остальным доставляем
                logger.info("dropping dead websocket in %s", room)
                self.disconnect(ws)


manager = ConnectionManager()


# ------------------------------------------------- отправка только после коммита

PENDING = "pending_ws"


def emit_after_commit(db: AsyncSession, room: str, type_: str, data: dict) -> None:
    """Ставит сообщение в очередь сессии; уйдёт в комнату после успешного commit.
    При откате транзакции сообщение пропадает (клиент не узнает о несуществующем)."""
    db.info.setdefault(PENDING, []).append((room, {"type": type_, "data": data}))


async def _send(items: list[tuple[str, dict]]) -> None:
    for room, message in items:
        await manager.send_to_room(room, message)


def flush_pending(session: Session) -> None:
    items = session.info.pop(PENDING, [])
    if items:
        asyncio.get_running_loop().create_task(_send(items))


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    flush_pending(session)


@event.listens_for(Session, "after_soft_rollback")
def _after_rollback(session: Session, previous_transaction) -> None:
    if previous_transaction.parent is None:  # откат всей транзакции, не SAVEPOINT обработчика
        session.info.pop(PENDING, None)
