from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from server.models.clan import Clan
from server.models.user import User


class ClanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, clan_id: int) -> Clan | None:
        return await self._session.get(Clan, clan_id)

    async def get_by_name(self, name: str) -> Clan | None:
        result = await self._session.execute(select(Clan).where(Clan.name == name))
        return result.scalar_one_or_none()

    async def create(self, name: str, description: str, owner_id: int) -> Clan:
        clan = Clan(name=name, description=description, owner_id=owner_id)
        self._session.add(clan)
        await self._session.flush()
        await self._session.refresh(clan)
        return clan

    async def get_all(self) -> list[Clan]:
        result = await self._session.execute(select(Clan).order_by(Clan.id.asc()))
        return list(result.scalars().all())

    async def get_members(self, clan_id: int) -> list[User]:
        result = await self._session.execute(
            select(User)
            .where(User.clan_id == clan_id)
            .order_by(User.level.desc(), User.id.asc())
        )
        return list(result.scalars().all())

    async def count_members(self, clan_id: int) -> int:
        result = await self._session.execute(
            select(User.clan_id).where(User.clan_id == clan_id)
        )
        return len(result.all())

    async def clear_members(self, clan_id: int) -> None:
        await self._session.execute(
            update(User).where(User.clan_id == clan_id).values(clan_id=None)
        )
        await self._session.flush()

    async def delete(self, clan: Clan) -> None:
        await self._session.delete(clan)
        await self._session.flush()
