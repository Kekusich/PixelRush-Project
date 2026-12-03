import asyncio
import json
from urllib.parse import urlencode

import websockets

from client.config import WS_BASE_URL
from shared.enums import WsConnectionState


_QUEUE_SIZE = 128
_BACKOFF_MAX = 30

# Для удобного импорта в Views
CONNECTING = WsConnectionState.CONNECTING
ONLINE = WsConnectionState.ONLINE
OFFLINE = WsConnectionState.OFFLINE


class WsClient:
    def __init__(self, on_message, on_state=None, queue_size: int = _QUEUE_SIZE) -> None:
        self._on_message = on_message
        self._on_state = on_state
        self._ws = None
        self._task: asyncio.Task | None = None
        self._sender_task: asyncio.Task | None = None
        self._channel = "canvas"
        self._token = ""
        self._online = asyncio.Event()
        self._stop = asyncio.Event()
        self._outgoing: asyncio.Queue = asyncio.Queue(maxsize=queue_size)

    async def connect(self, channel: str, token: str) -> None:
        if self._task is not None and not self._task.done():
            await self.close()
        self._channel = channel
        self._token = token
        while not self._outgoing.empty():
            self._outgoing.get_nowait()
        self._stop.clear()
        self._task = asyncio.create_task(self._run())
        self._sender_task = asyncio.create_task(self._sender())

    def send(self, payload: dict) -> None:
        try:
            self._outgoing.put_nowait(payload)
        except asyncio.QueueFull:
            try:
                self._outgoing.get_nowait()
                self._outgoing.put_nowait(payload)
            except asyncio.QueueEmpty:
                pass

    async def _run(self) -> None:
        url = f"{WS_BASE_URL}/ws/{self._channel}?{urlencode({'token': self._token})}"
        backoff = 1
        while not self._stop.is_set():
            self._set_state(WsConnectionState.CONNECTING)
            try:
                async with websockets.connect(url, ping_interval=20, ping_timeout=20) as ws:
                    self._ws = ws
                    backoff = 1
                    self._online.set()
                    self._set_state(WsConnectionState.ONLINE)
                    try:
                        async for raw in ws:
                            await self._dispatch(raw)
                    finally:
                        self._ws = None
                        self._online.clear()
            except (websockets.ConnectionClosed, OSError):
                pass
            if self._stop.is_set():
                break
            self._set_state(WsConnectionState.OFFLINE)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, _BACKOFF_MAX)

    async def _dispatch(self, raw) -> None:
        try:
            data = json.loads(raw)
        except ValueError:
            return
        try:
            result = self._on_message(data)
            if asyncio.iscoroutine(result):
                await result
        except Exception:
            pass

    async def _sender(self) -> None:
        while True:
            payload = await self._outgoing.get()
            if payload is None:
                break
            await self._deliver(payload)

    async def _deliver(self, payload: dict) -> None:
        while not self._stop.is_set():
            await self._online.wait()
            ws = self._ws
            if ws is None:
                await asyncio.sleep(0.05)
                continue
            try:
                await ws.send(json.dumps(payload))
                return
            except (websockets.ConnectionClosed, OSError):
                await asyncio.sleep(0.1)
        self._requeue(payload)

    def _requeue(self, payload: dict) -> None:
        try:
            self._outgoing.put_nowait(payload)
        except asyncio.QueueFull:
            try:
                self._outgoing.get_nowait()
                self._outgoing.put_nowait(payload)
            except asyncio.QueueEmpty:
                pass

    def _set_state(self, state: str) -> None:
        if self._on_state is not None:
            self._on_state(state)

    async def close(self) -> None:
        self._stop.set()
        self._online.set()
        await self._outgoing.put(None)
        ws = self._ws
        if ws is not None:
            try:
                await ws.close()
            except Exception:
                pass
        tasks = [t for t in (self._task, self._sender_task) if t is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._ws = None
        self._set_state(WsConnectionState.OFFLINE)