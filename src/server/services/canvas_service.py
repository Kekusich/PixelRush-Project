import asyncio
import logging
import math
import time
from contextlib import asynccontextmanager

from fastapi import WebSocket

from server.core.postgres import create_async_session
from server.core.redis import get_redis_binary
from server.repositories.canvas_repo import CanvasRepository
from server.wbsockets.manager import manager
from server.wbsockets.pixel_batcher import PixelBatcher
from shared.board import (
    BOARD_CELLS,
    BOARD_HEIGHT,
    BOARD_WIDTH,
    DEFAULT_COLOR_INDEX,
    PALETTE_INDEX,
    PLACE_COOLDOWN_SECONDS,
    pack_board_init,
)
from shared.enums.ws import WsErrorCode
from shared.schemas.ws import (
    ErrorMessage,
    WsUserInfo,
)
from shared.schemas.canvas import CooldownMessage

logger = logging.getLogger(__name__)

FLUSH_INTERVAL_SECONDS = 10.0
CANVAS_KEY = "canvas"


def _error_payload(code: WsErrorCode, message: str) -> dict:
    return ErrorMessage(code=code, message=message).model_dump()

def _monotonic() -> float:
    return time.monotonic()


@asynccontextmanager
async def _postgres_repo():
    async with create_async_session() as session:
        yield CanvasRepository(session)
        await session.commit()


class CanvasService:
    def __init__(self) -> None:
        self._board = bytearray(BOARD_CELLS)
        self._cached_init_bytes: bytes | None = None
        self._stats: dict[int, int] = {}
        self._last_place: dict[int, float] = {}
        self._changed = False
        self._flush_task: asyncio.Task | None = None
        self._batcher = PixelBatcher()
        self._started = False
        self._repo_provider = None
        self._redis = None

    @property
    def started(self) -> bool:
        return self._started

    async def start(self, repo_provider=None, redis_client=None) -> None:
        if self._started:
            return
        self._repo_provider = repo_provider or _postgres_repo
        self._redis = redis_client or get_redis_binary()
        await self._load_board()
        self._batcher.start()
        self._flush_task = asyncio.create_task(self._flush_loop())
        self._started = True

    async def stop(self) -> None:
        if not self._started:
            return
        self._started = False
        if self._flush_task is not None:
            self._flush_task.cancel()
            await asyncio.gather(self._flush_task, return_exceptions=True)
            self._flush_task = None
        await self._batcher.stop()
        await self.flush_now()

    def board_init_bytes(self) -> bytes:
        if self._cached_init_bytes is None:
            self._cached_init_bytes = pack_board_init(self._board)
        return self._cached_init_bytes

    def cooldown_left(self, user_id: int) -> int:
        last = self._last_place.get(user_id)
        if last is None:
            return 0
        return max(0, math.ceil(PLACE_COOLDOWN_SECONDS - (_monotonic() - last)))

    async def place(self, websocket: WebSocket, user: WsUserInfo, x: int, y: int, color: str) -> None:
        if not self._started:
            await manager.send(
                websocket,
                _error_payload(WsErrorCode.SERVICE_UNAVAILABLE, "Сервис холста временно недоступен"),
            )
            return
        if color not in PALETTE_INDEX:
            await manager.send(websocket, _error_payload(WsErrorCode.INVALID_COLOR, "Недопустимый цвет пикселя"))
            return
        if not (0 <= x < BOARD_WIDTH and 0 <= y < BOARD_HEIGHT):
            await manager.send(websocket, _error_payload(WsErrorCode.INVALID_POSITION, "Пиксель вне границ холста"))
            return

        color_index = PALETTE_INDEX[color]
        cell_offset = y * BOARD_WIDTH + x
        if self._board[cell_offset] == color_index:
            return

        left = self.cooldown_left(user.user_id)
        if left > 0:
            await manager.send(websocket, CooldownMessage(retry_after=left, x=x, y=y).model_dump())
            return

        self._last_place[user.user_id] = _monotonic()
        self._board[cell_offset] = color_index
        self._cached_init_bytes = None
        self._changed = True
        self._stats[user.user_id] = self._stats.get(user.user_id, 0) + 1

        await self._write_cell_to_redis(cell_offset, color_index)
        await self._batcher.add(x=x, y=y, color_idx=color_index, user_id=user.user_id)

    async def _load_board(self) -> None:
        if await self._load_board_from_redis():
            self._cached_init_bytes = None
            return
        async with self._repo_provider() as repo:
            snapshot = await repo.load_snapshot()
            if snapshot is not None and len(snapshot) == BOARD_CELLS:
                self._board[:] = snapshot
            else:
                for x, y, color in await repo.load_legacy_pixels():
                    self._board[y * BOARD_WIDTH + x] = PALETTE_INDEX.get(color, DEFAULT_COLOR_INDEX)
                self._changed = True
        self._cached_init_bytes = None
        await self._sync_board_to_redis()

    async def _load_board_from_redis(self) -> bool:
        try:
            raw = await self._redis.get(CANVAS_KEY)
        except Exception:
            logger.warning("canvas: Redis недоступен - холст взят из PostgreSQL")
            return False
        if raw is None or len(raw) != BOARD_CELLS:
            return False
        self._board[:] = raw
        return True

    async def _write_cell_to_redis(self, offset: int, value: int) -> None:
        try:
            await self._redis.setrange(CANVAS_KEY, offset, bytes([value]))
        except Exception:
            logger.warning("canvas: не удалось записать клетку в Redis")

    async def _sync_board_to_redis(self) -> None:
        try:
            await self._redis.set(CANVAS_KEY, bytes(self._board))
        except Exception:
            logger.warning("canvas: не удалось синхронизировать доску с Redis")

    async def _flush_loop(self) -> None:
        while True:
            await asyncio.sleep(FLUSH_INTERVAL_SECONDS)
            await self.flush_now()

    async def flush_now(self) -> None:
        if not self._changed and not self._stats:
            return
        stats = dict(self._stats)
        self._stats.clear()
        had_changes = self._changed
        self._changed = False
        try:
            async with self._repo_provider() as repo:
                if had_changes:
                    await repo.save_snapshot(bytes(self._board))
                await repo.add_pixel_counts(stats)
        except Exception:
            if had_changes:
                self._changed = True
            for user_id, added in stats.items():
                self._stats[user_id] = self._stats.get(user_id, 0) + added
            logger.warning("canvas: не удалось записать снапшот в PostgreSQL")
        await self._sync_board_to_redis()


canvas_service = CanvasService()