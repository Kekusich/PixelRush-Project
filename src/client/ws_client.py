import asyncio
import json
from urllib.parse import urlencode

import websockets

from client.config import WS_BASE_URL
from shared.enums.ws import WsCloseCode, WsConnectionState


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
        self._query_params: dict[str, str] = {}
        self._online = asyncio.Event()
        self._stop = asyncio.Event()
        self._outgoing: asyncio.Queue = asyncio.Queue(maxsize=queue_size)

    async def connect(self, channel: str, token: str, query_params: dict[str, str] | None = None) -> None:
        if self._task is not None and not self._task.done():
            await self.close()
        self._channel = channel
        self._token = token
        self._query_params = query_params or {}
        self._clear_outgoing()
        self._stop.clear()
        self._task = asyncio.create_task(self._run())
        self._sender_task = asyncio.create_task(self._sender())

    def send(self, payload: dict) -> bool:
        if not self._online.is_set() or self._ws is None:
            return False
        try:
            self._outgoing.put_nowait(payload)
            return True
        except asyncio.QueueFull:
            return False

    def _clear_outgoing(self) -> None:
        while not self._outgoing.empty():
            try:
                item = self._outgoing.get_nowait()
                if item is None:
                    self._outgoing.put_nowait(None)
                    break
            except asyncio.QueueEmpty:
                break

    async def _run(self) -> None:
        params = {"token": self._token, **self._query_params}
        url = f"{WS_BASE_URL}/ws/{self._channel}?{urlencode(params)}"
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
                        self._clear_outgoing()
            except websockets.ConnectionClosed as exc:
                if exc.code in (WsCloseCode.FORBIDDEN, WsCloseCode.NOT_FOUND):
                    self._set_state(WsConnectionState.OFFLINE)
                    return
            except OSError:
                pass
            if self._stop.is_set():
                break
            self._set_state(WsConnectionState.OFFLINE)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, _BACKOFF_MAX)

    async def _dispatch(self, raw: str | bytes) -> None:
        if isinstance(raw, bytes):
            data = raw
        else:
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
        ws = self._ws
        if ws is None or not self._online.is_set():
            return
        try:
            await ws.send(json.dumps(payload))
        except (websockets.ConnectionClosed, OSError):
            pass

    def _set_state(self, state: str) -> None:
        if self._on_state is not None:
            self._on_state(state)

    async def close(self) -> None:
        if self._stop.is_set():
            return
        self._stop.set()
        self._online.clear()
        self._set_state(WsConnectionState.OFFLINE)

        try:
            self._outgoing.put_nowait(None)
        except asyncio.QueueFull:
            pass

        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None

        current = asyncio.current_task()
        for task in (self._task, self._sender_task):
            if task is not None and task is not current and not task.done():
                task.cancel()
        self._task = None
        self._sender_task = None