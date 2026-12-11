import asyncio
import logging
import time

from server.wbsockets.manager import manager
from shared.board import pack_pixels_batch
from shared.enums.ws import WsChannel

logger = logging.getLogger(__name__)

BATCH_MIN_SIZE = 5
BATCH_MIN_INTERVAL_SECONDS = 0.05
BATCH_MAX_LATENCY_SECONDS = 0.1
BATCH_MAX_SIZE = 64
FLUSH_TICK_SECONDS = 0.02


class PixelBatcher:
    def __init__(self) -> None:
        self._pending: list[tuple[int, int, int, int]] = []
        self._oldest_ts: float | None = None
        self._last_flush_ts = time.monotonic()
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._flush_loop())

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None
        await self.flush()

    async def add(self, x: int, y: int, color_idx: int, user_id: int) -> None:
        if self._oldest_ts is None:
            self._oldest_ts = time.monotonic()
        self._pending.append((x, y, color_idx, user_id))
        if len(self._pending) >= BATCH_MAX_SIZE:
            await self.flush()

    async def flush(self) -> None:
        if not self._pending:
            return
        batch = self._pending
        self._pending = []
        self._oldest_ts = None
        self._last_flush_ts = time.monotonic()
        try:
            payload = pack_pixels_batch(batch)
            await manager.broadcast_bytes(WsChannel.CANVAS, payload)
        except Exception:
            logger.warning("pixel_batcher: не удалось разослать батч пикселей")

    async def _flush_loop(self) -> None:
        while True:
            await asyncio.sleep(FLUSH_TICK_SECONDS)
            if not self._pending or self._oldest_ts is None:
                continue
            now = time.monotonic()
            ready_by_size = (
                len(self._pending) >= BATCH_MIN_SIZE
                and (now - self._last_flush_ts) >= BATCH_MIN_INTERVAL_SECONDS
            )
            ready_by_time = (now - self._oldest_ts) >= BATCH_MAX_LATENCY_SECONDS
            if ready_by_size or ready_by_time:
                await self.flush()
