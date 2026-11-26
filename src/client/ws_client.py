import asyncio
import json

import websockets
from websockets.exceptions import InvalidStatus

from client.config import WS_BASE_URL


class WsClient:
    def __init__(self, on_message) -> None:
        self._on_message = on_message
        self._ws = None
        self._task: asyncio.Task | None = None
        self._channel = "canvas"
        self._token: str | None = None

    async def connect(self, channel: str, token: str | None = None) -> None:
        if not token:
            raise ValueError("Для WebSocket-подключения нужен session-токен")
        self._channel = channel
        self._token = token
        if self._task is not None:
            self._task.cancel()
        self._task = asyncio.create_task(self._run())

    async def _run(self) -> None:
        url = f"{WS_BASE_URL}/ws/{self._channel}?token={self._token}"
        backoff = 1
        while True:
            try:
                async with websockets.connect(url) as ws:
                    self._ws = ws
                    backoff = 1
                    async for raw in ws:
                        await self._on_message(json.loads(raw))
            except asyncio.CancelledError:
                raise
            except (websockets.ConnectionClosed, OSError):
                self._ws = None
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30)
            except InvalidStatus:
                self._ws = None
                return

    async def send(self, payload: dict) -> None:
        if self._ws is not None:
            await self._ws.send(json.dumps(payload))

    async def close(self) -> None:
        if self._task is not None:
            self._task.cancel()
            self._task = None
        if self._ws is not None:
            await self._ws.close()
            self._ws = None