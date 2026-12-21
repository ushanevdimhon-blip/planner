"""Эндпоинт /ws: одно соединение на вкладку.

Подключение: ws(s)://host/ws?token=<JWT> (браузерный WebSocket не шлёт заголовки).
Комната user:{id} подключается автоматически. Остальные клиент запрашивает сам:
  -> {"action": "subscribe",   "room": "team:5"}
  -> {"action": "unsubscribe", "room": "team:5"}
  -> {"action": "ping"}
  <- {"type": "subscribed" | "unsubscribed" | "pong" | "error", ...}
Сообщения комнат: {"type": "<событие>", "data": {...}} (см. ws.emit_after_commit).
Токен проверяется при подключении; после истечения (15 мин) уже открытое соединение живёт.
"""
import logging
import re

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.db import SessionLocal
from app.core.permissions import get_effective_role
from app.core.security import TokenError, verify_jwt_token
from app.core.ws import manager
from app.modules.users.models import User

logger = logging.getLogger(__name__)
router = APIRouter(tags=["realtime"])

MAX_ROOMS = 50
ROOM_RE = re.compile(r"^(user|team):(\d+)$")


async def authenticate(db: AsyncSession, token: str | None) -> int | None:
    """id пользователя по JWT или None."""
    if not token:
        return None
    try:
        user_id = int(verify_jwt_token(token)["sub"])
    except (TokenError, ValueError, KeyError):
        return None
    return user_id if await db.get(User, user_id) is not None else None


async def can_join(db: AsyncSession, user_id: int, room: str) -> bool:
    m = ROOM_RE.match(room)
    if m is None:
        return False
    kind, obj_id = m.group(1), int(m.group(2))
    if kind == "user":
        return obj_id == user_id  # только своя комната
    user = await db.get(User, user_id, options=[selectinload(User.role)])
    if user is None:
        return False
    # доска команды: любой, кто видит команду (Организатор, Куратор, Тимлид, Студент)
    return await get_effective_role(db, user, team_id=obj_id) is not None


async def handle_message(db: AsyncSession, user_id: int, ws: WebSocket, msg: object) -> dict:
    if not isinstance(msg, dict):
        return {"type": "error", "detail": "bad message"}
    action, room = msg.get("action"), msg.get("room")

    if action == "ping":
        return {"type": "pong"}
    if action == "subscribe":
        if not isinstance(room, str) or not await can_join(db, user_id, room):
            return {"type": "error", "room": room, "detail": "forbidden"}
        if room not in manager.rooms_of(ws) and len(manager.rooms_of(ws)) >= MAX_ROOMS:
            return {"type": "error", "room": room, "detail": "too many rooms"}
        manager.join(ws, room)
        return {"type": "subscribed", "room": room}
    if action == "unsubscribe":
        if isinstance(room, str) and room != f"user:{user_id}":
            manager.leave(ws, room)
        return {"type": "unsubscribed", "room": room}
    return {"type": "error", "detail": "unknown action"}


@router.websocket("/ws")
async def ws_endpoint(ws: WebSocket, token: str | None = None):
    async with SessionLocal() as db:
        user_id = await authenticate(db, token)
    if user_id is None:
        await ws.close(code=1008)  # policy violation: не авторизован
        return

    await manager.connect(ws)
    manager.join(ws, f"user:{user_id}")
    try:
        while True:
            try:
                msg = await ws.receive_json()
            except ValueError:
                await ws.send_json({"type": "error", "detail": "invalid json"})
                continue
            async with SessionLocal() as db:  # короткая сессия на сообщение, не на всё соединение
                reply = await handle_message(db, user_id, ws, msg)
            await ws.send_json(reply)
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws)
