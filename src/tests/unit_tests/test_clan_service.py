
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from server.services.clan_service import ClanService
from server.exceptions.clan import (
    AlreadyInClanError,
    AlreadyOwnerError,
    ClanForbiddenError,
    ClanFullError,
    ClanNameTakenError,
    NotClanMemberError,
    NotInClanError,
)


def make_user(user_id, nickname, level=1, clan_id=1):
    user = MagicMock()
    user.id = user_id
    user.nickname = nickname
    user.level = level
    user.clan_id = clan_id
    return user


def make_clan(owner_id=1, clan_id=1):
    clan = MagicMock()
    clan.id = clan_id
    clan.owner_id = owner_id
    clan.name = "TestClan"
    clan.description = "Description"
    clan.max_members = 25
    return clan


@pytest.fixture
def service():
    session = AsyncMock()
    obj = ClanService(session)
    obj._clans = AsyncMock()
    return obj


# Глава успешно покидает клан, если он единственный участник
@pytest.mark.asyncio
async def test_owner_leaves_empty_clan(service):
    user = make_user(1, "Player1")
    clan = make_clan()

    service._clans.get_by_id.return_value = clan
    service._clans.get_members.return_value = [user]

    with patch(
        "server.services.clan_service.sessions.update_session_clan",
        new_callable=AsyncMock
    ):
        await service.leave_clan(user, "token")

    assert user.clan_id is None
    service._clans.delete.assert_awaited_once_with(clan)


# При выходе обычного участника глава не меняется
@pytest.mark.asyncio
async def test_regular_member_leaves_clan(service):
    user = make_user(2, "Player2")
    clan = make_clan(owner_id=1)

    service._clans.get_by_id.return_value = clan
    service._clans.get_members.return_value = [
        make_user(1, "Owner"),
        user,
    ]

    with patch(
        "server.services.clan_service.sessions.update_session_clan",
        new_callable=AsyncMock
    ):
        await service.leave_clan(user, "token")

    assert user.clan_id is None
    assert clan.owner_id == 1
    service._clans.delete.assert_not_awaited()


# При выходе главы новым владельцем становится
# следующий участник клана в списке 
@pytest.mark.asyncio
async def test_owner_leave_assigns_first_remaining_member(service):
    owner = make_user(1, "Owner", 10)
    weak = make_user(2, "Weak", 2)
    strong = make_user(3, "Strong", 20)

    clan = make_clan(owner_id=1)

    service._clans.get_by_id.return_value = clan

    service._clans.get_members.return_value = [
        owner, weak, strong
    ]

    with patch(
        "server.services.clan_service.sessions.update_session_clan",
        new_callable=AsyncMock
    ):
        await service.leave_clan(owner, "token")

    assert clan.owner_id == weak.id


# Нельзя выйти из клана, если пользователь не состоит в нем
@pytest.mark.asyncio
async def test_leave_clan_without_membership(service):
    user = make_user(1, "Player")
    user.clan_id = None

    with pytest.raises(NotInClanError):
        await service.leave_clan(user, "token")


# Пользователь не может вступить в другой клан,
# уже состоя в одном
@pytest.mark.asyncio
async def test_join_second_clan_is_rejected(service):
    user = make_user(1, "Player", clan_id=1)

    with pytest.raises(AlreadyInClanError):
        await service.join_clan(user, 2, "token")

    service._clans.get_by_id.assert_not_awaited()


# Нельзя вступить в заполненный клан
@pytest.mark.asyncio
async def test_join_full_clan_is_rejected(service):
    user = make_user(2, "Player", clan_id=None)
    clan = make_clan()
    clan.max_members = 2

    service._clans.get_by_id.return_value = clan
    service._clans.count_members.return_value = 2

    with pytest.raises(ClanFullError):
        await service.join_clan(user, 1, "token")

    assert user.clan_id is None


# Глава не может передать владение самому себе
@pytest.mark.asyncio
async def test_owner_cannot_transfer_clan_to_self(service):
    owner = make_user(1, "Owner")
    clan = make_clan()

    service._clans.get_by_id.return_value = clan

    with pytest.raises(AlreadyOwnerError):
        await service.transfer_ownership(
            owner, 1, "Owner"
        )


# Нельзя передать владение пользователю,
# который не состоит в клане
@pytest.mark.asyncio
async def test_transfer_to_non_member_is_rejected(service):
    owner = make_user(1, "Owner")
    clan = make_clan()

    service._clans.get_by_id.return_value = clan
    service._clans.get_members.return_value = [
        owner,
        make_user(2, "Member"),
    ]

    with pytest.raises(NotClanMemberError):
        await service.transfer_ownership(
            owner, 1, "Guest"
        )


# Обычный участник не может изменить информацию клана
@pytest.mark.asyncio
async def test_non_owner_cannot_update_clan(service):
    member = make_user(2, "Member")
    clan = make_clan(owner_id=1)

    service._clans.get_by_id.return_value = clan

    from shared.schemas.clan import UpdateClanRequest

    payload = UpdateClanRequest(name="NewName")

    with pytest.raises(ClanForbiddenError):
        await service.update_clan(member, 1, payload)
