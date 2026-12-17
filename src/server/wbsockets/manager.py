import asyncio
import json
import logging
import uuid
from collections import defaultdict
from dataclasses import dataclass

from fastapi import WebSocket

from shared.enums.ws import WsCloseCode
from server.core.redis import get_redis
from server.settings import settings

logger = logging.getLogger(__name__)

WS_CONN_KEY_PREFIX = "ws:conn:"


def _conn_key(user_id: int) -> str:
    return f"{WS_CONN_KEY_PREFIX}{user_id}"

def room_key(channel: str, channel_id: str | None = None) -> str:
    return f"{channel}:{channel_id}" if channel_id else str(channel)

@dataclass(slots=True)
class Connection:
    ws: WebSocket
    channel: str
    room: str
    user_id: int
    nickname: str
    conn_id: str
    channel_id: str | None = None


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[WebSocket, Connection] = {}
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(
        self,
        channel: str,
        ws: WebSocket,
        user_id: int,
        nickname: str,
        channel_id: str | None = None,
        join_room: bool = True,
    ) -> None:
        await ws.accept()
        conn_id = uuid.uuid4().hex
        room = room_key(channel, channel_id)
        self._connections[ws] = Connection(
            ws=ws,
            channel=str(channel),
            room=room,
            user_id=user_id,
            nickname=nickname,
            conn_id=conn_id,
            channel_id=channel_id,
        )
        
        if join_room:
            self._rooms[room].add(ws)
        if user_id > 0:
            await self._register(user_id, conn_id, str(channel), channel_id)

    def join_room(self, channel: str, ws: WebSocket) -> None:
        if ws in self._connections:
            self._rooms[channel].add(ws)

    async def disconnect(self, ws: WebSocket) -> Connection | None:
        conn = self._connections.pop(ws, None)
        if conn is not None:
            room_set = self._rooms.get(conn.room)
            if room_set is not None:
                room_set.discard(ws)
                if not room_set:
                    del self._rooms[conn.room]  
            if conn.user_id > 0:
                await self._unregister(conn.user_id, conn.conn_id)
        return conn

    async def send(self, ws: WebSocket, payload: dict) -> bool:
        try:
            await ws.send_json(payload)
            return True
        except Exception:
            return False

    async def send_bytes(self, ws: WebSocket, data: bytes) -> bool:
        try:
            await ws.send_bytes(data)
            return True
        except Exception:
            return False

    async def broadcast(self, channel: str, payload: dict, exclude: WebSocket | None = None) -> None:
        targets = [ws for ws in self._rooms.get(channel, ()) if ws is not exclude]
        if not targets:
            return
        results = await asyncio.gather(*(self.send(ws, payload) for ws in targets))
        for ws, ok in zip(targets, results):
            if not ok:
                await self.disconnect(ws)

    async def broadcast_bytes(self, channel: str, data: bytes, exclude: WebSocket | None = None) -> None:
        targets = [ws for ws in self._rooms.get(channel, ()) if ws is not exclude]
        if not targets:
            return
        results = await asyncio.gather(*(self.send_bytes(ws, data) for ws in targets))
        for ws, ok in zip(targets, results):
            if not ok:
                await self.disconnect(ws)

    async def send_to_user(self, user_id: int, payload: dict) -> int:
        targets = [ws for ws, conn in self._connections.items() if conn.user_id == user_id]
        sent = 0
        dead: list[WebSocket] = []
        for ws in targets:
            if await self.send(ws, payload):
                sent += 1
            else:
                dead.append(ws)
        for ws in dead:
            await self.disconnect(ws)
        return sent

    async def kick_from_room(self, room: str, user_id: int, payload: dict) -> None:
        targets = [
            ws
            for ws in list(self._rooms.get(room, ()))
            if (conn := self._connections.get(ws)) is not None and conn.user_id == user_id
        ]
        for ws in targets:
            await self.send(ws, payload)
            try:
                await ws.close(code=WsCloseCode.FORBIDDEN)
            except Exception:
                pass
            await self.disconnect(ws)

    async def _register(self, user_id: int, conn_id: str, channel: str, channel_id: str | None = None) -> None:
        try:
            payload = json.dumps({"conn_id": conn_id, "channel": channel, "channel_id": channel_id})
            await get_redis().set(_conn_key(user_id), payload, ex=settings.WS_CONN_TTL_SECONDS)
        except Exception:
            logger.warning("manager: реестр подключений в Redis недоступен")

    async def _unregister(self, user_id: int, conn_id: str) -> None:
        try:
            redis = get_redis()
            key = _conn_key(user_id)
            raw = await redis.get(key)
            if raw is None:
                return
            if json.loads(raw).get("conn_id") == conn_id:
                await redis.delete(key)
        except Exception:
            logger.warning("manager: очистка реестра подключений в Redis не удалась")


manager = ConnectionManager()