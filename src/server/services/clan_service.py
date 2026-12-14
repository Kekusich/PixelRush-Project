from sqlalchemy.ext.asyncio import AsyncSession

from server.core import sessions
from server.exceptions.clan import (
    AlreadyInClanError,
    AlreadyOwnerError,
    ClanForbiddenError,
    ClanFullError,
    ClanNameTakenError,
    ClanNotFoundError,
    NotClanMemberError,
    NotInClanError,
)
from server.models.clan import Clan
from server.models.user import User
from server.repositories.clan_repo import ClanRepository
from shared.schemas.clan import (
    ClanListItem,
    ClanMemberResponse,
    ClanResponse,
    CreateClanRequest,
    UpdateClanRequest,
)


class ClanService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._clans = ClanRepository(session)

    def _member_response(self, member: User, clan: Clan) -> ClanMemberResponse:
        return ClanMemberResponse(
            user_id=member.id,
            nickname=member.nickname,
            level=member.level,
            is_owner=member.id == clan.owner_id,
        )

    async def _clan_response(self, clan: Clan) -> ClanResponse:
        members = await self._clans.get_members(clan.id)
        members.sort(key=lambda m: (m.id != clan.owner_id, m.id))
        owner = next((m for m in members if m.id == clan.owner_id), None)
        return ClanResponse(
            id=clan.id,
            name=clan.name,
            description=clan.description,
            owner_id=clan.owner_id,
            owner_nickname=owner.nickname if owner else "",
            max_members=clan.max_members,
            current_members=len(members),
            members=[self._member_response(m, clan) for m in members],
            created_at=clan.created_at,
        )

    async def _require_clan(self, clan_id: int) -> Clan:
        clan = await self._clans.get_by_id(clan_id)
        if clan is None:
            raise ClanNotFoundError
        return clan

    async def _require_owner(self, clan: Clan, user: User) -> None:
        if clan.owner_id != user.id:
            raise ClanForbiddenError

    async def list_clans(self) -> list[ClanListItem]:
        clans = await self._clans.get_all()
        items: list[ClanListItem] = []
        for clan in clans:
            current = await self._clans.count_members(clan.id)
            items.append(
                ClanListItem(
                    id=clan.id,
                    name=clan.name,
                    description=clan.description,
                    current_members=current,
                    max_members=clan.max_members,
                )
            )
        return items

    async def create_clan(self, user: User, payload: CreateClanRequest, token: str) -> ClanResponse:
        name = payload.name.strip()
        description = payload.description.strip()
        if user.clan_id is not None:
            raise AlreadyInClanError
        if await self._clans.get_by_name(name) is not None:
            raise ClanNameTakenError

        clan = await self._clans.create(name=name, description=description, owner_id=user.id)
        user.clan_id = clan.id
        await self._session.flush()
        await sessions.update_session_clan(token, clan.id)
        return await self._clan_response(clan)

    async def get_clan(self, clan_id: int) -> ClanResponse:
        clan = await self._require_clan(clan_id)
        return await self._clan_response(clan)

    async def join_clan(self, user: User, clan_id: int, token: str) -> ClanResponse:
        if user.clan_id is not None:
            raise AlreadyInClanError
        clan = await self._require_clan(clan_id)
        if await self._clans.count_members(clan.id) >= clan.max_members:
            raise ClanFullError

        user.clan_id = clan.id
        await self._session.flush()
        await sessions.update_session_clan(token, clan.id)
        return await self._clan_response(clan)

    async def leave_clan(self, user: User, token: str) -> None:
        if user.clan_id is None:
            raise NotInClanError
        clan = await self._require_clan(user.clan_id)

        user.clan_id = None
        await self._session.flush()

        if clan.owner_id == user.id:
            remaining = [
                m for m in await self._clans.get_members(clan.id)
                if m.id != user.id
            ]
            if remaining:
                clan.owner_id = remaining[0].id
                await self._session.flush()
            else:
                await self._clans.delete(clan)

        await sessions.update_session_clan(token, None)

    async def update_clan(self, user: User, clan_id: int, payload: UpdateClanRequest) -> ClanResponse:
        clan = await self._require_clan(clan_id)
        await self._require_owner(clan, user)

        if payload.name is not None:
            name = payload.name.strip()
            existing = await self._clans.get_by_name(name)
            if existing is not None and existing.id != clan.id:
                raise ClanNameTakenError
            clan.name = name
        if payload.description is not None:
            clan.description = payload.description.strip()

        await self._session.flush()
        await self._session.refresh(clan)
        return await self._clan_response(clan)

    async def transfer_ownership(self, user: User, clan_id: int, nickname: str) -> ClanResponse:
        clan = await self._require_clan(clan_id)
        await self._require_owner(clan, user)
        if nickname.strip() == user.nickname:
            raise AlreadyOwnerError

        target = next((m for m in await self._clans.get_members(clan.id) if m.nickname == nickname), None)
        if target is None:
            raise NotClanMemberError

        clan.owner_id = target.id
        await self._session.flush()
        await self._session.refresh(clan)
        return await self._clan_response(clan)

    async def disband_clan(self, user: User, clan_id: int, token: str) -> None:
        clan = await self._require_clan(clan_id)
        await self._require_owner(clan, user)

        await self._clans.clear_members(clan.id)
        await self._clans.delete(clan)
        await sessions.update_session_clan(token, None) 