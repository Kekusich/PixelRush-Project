from sqlalchemy import select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from server.models.canvas_snapshot import CanvasSnapshot
from server.models.user import User

SNAPSHOT_ROW_ID = 1


class CanvasRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def load_snapshot(self) -> bytes | None:
        result = await self._session.execute(
            select(CanvasSnapshot.pixels).where(CanvasSnapshot.id == SNAPSHOT_ROW_ID)
        )
        return result.scalar_one_or_none()

    async def save_snapshot(self, pixels: bytes) -> None:
        stmt = pg_insert(CanvasSnapshot).values(id=SNAPSHOT_ROW_ID, pixels=pixels)
        stmt = stmt.on_conflict_do_update(index_elements=["id"], set_={"pixels": stmt.excluded.pixels})
        await self._session.execute(stmt)

    async def load_legacy_pixels(self) -> list[tuple[int, int, str]]:
        try:
            result = await self._session.execute(text("SELECT x, y, color FROM pixels"))
        except Exception:
            return []
        return [(int(x), int(y), str(color)) for x, y, color in result.all()]

    async def add_pixel_counts(self, counts: dict[int, int]) -> None:
        for user_id, added in counts.items():
            await self._session.execute(
                update(User).where(User.id == user_id).values(pixels_placed=User.pixels_placed + added)
            )
