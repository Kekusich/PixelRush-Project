import asyncio
import json

import websockets

from client.config import WS_BASE_URL


class WsClient:
    def __init__(self, on_message) -> None:
        self._on_message = on_message
        self._ws = None
        self._task: asyncio.Task | None = None
        self._channel = "canvas"

    async def connect(self, channel: str) -> None:
        self._channel = channel
        self._task = asyncio.create_task(self._run())

    async def _run(self) -> None:
        url = f"{WS_BASE_URL}/ws/{self._channel}"
        backoff = 1
        while True:
            try:
                async with websockets.connect(url) as ws:
                    self._ws = ws
                    backoff = 1
                    async for raw in ws:
                        await self._on_message(json.loads(raw))
            except (websockets.ConnectionClosed, OSError):
                self._ws = None
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30)

    async def send(self, payload: dict) -> None:
        if self._ws is not None:
            await self._ws.send(json.dumps(payload))

    async def close(self) -> None:
        if self._task is not None:
            self._task.cancel()