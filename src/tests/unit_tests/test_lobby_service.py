
import json
import pytest

from unittest.mock import AsyncMock, patch

from server.services.lobby_service import LobbyService
from server.exceptions.lobby import (
    LobbyForbiddenError,
    LobbyFullError,
    TeamFullError,
)
from shared.enums.lobby import (
    LobbyMode,
    LobbyFormat,
    LobbyStatus,
    Team,
)


class FakeRedis:
    def __init__(self):
        self.data = {}

    async def get(self, key):
        return self.data.get(key)

    async def set(self, key, value, ex=None):
        self.data[key] = value

    async def delete(self, key):
        self.data.pop(key, None)

    async def scan_iter(self, match="*"):
        import fnmatch
        for key in list(self.data):
            if fnmatch.fnmatch(key, match):
                yield key


@pytest.fixture
def redis():
    return FakeRedis()


@pytest.fixture
def service(redis):
    obj = LobbyService()
    return obj


def create_corridor_lobby(
    lobby_id="test1234",
    players=None,
    status="waiting",
    fmt="2p"
):
    return {
        "id": lobby_id,
        "mode": "corridor",
        "format": fmt,
        "creator_id": 1,
        "creator_nickname": "Player1",
        "status": status,
        "players": players or [
            {"user_id": 1, "nickname": "Player1"}
        ],
        "countdown_ends_at": None,
    }


def create_clash_lobby():
    return {
        "id": "test1234",
        "mode": "clash",
        "format": "1x1",
        "creator_id": 1,
        "creator_nickname": "Player1",
        "status": "waiting",
        "teams": {
            "azure": [],
            "ruby": [],
        },
        "unassigned": [
            {"user_id": 1, "nickname": "Player1"},
        ],
        "countdown_ends_at": None,
    }


# Созданное лобби содержит своего создателя
@pytest.mark.asyncio
async def test_created_lobby_contains_creator(redis):
    from shared.schemas.lobby import CreateLobbyRequest

    service = LobbyService()

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ), patch(
        "server.services.lobby_service.uuid.uuid4"
    ) as uuid_mock:

        uuid_mock.return_value.hex = "test12345678"

        result = await service.create_lobby(
            CreateLobbyRequest(
                mode=LobbyMode.CORRIDOR,
                format=LobbyFormat.DUEL
            ),
            1,
            "Player1"
        )

    assert result.creator_id == 1
    assert result.current_players == 1


# Нельзя присоединиться к заполненному лобби
@pytest.mark.asyncio
async def test_join_full_lobby(redis):
    service = LobbyService()

    key = "lobby_corridor:test1234"
    data = create_corridor_lobby(
        players=[
            {"user_id": 1, "nickname": "P1"},
            {"user_id": 2, "nickname": "P2"},
        ]
    )
    redis.data[key] = json.dumps(data)

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        with pytest.raises(LobbyFullError):
            await service.join_lobby(
                "test1234", 3, "P3"
            )


# Повторное присоединение пользователя
# не должно создавать дубликаты
@pytest.mark.asyncio
async def test_join_same_lobby_twice(redis):
    service = LobbyService()

    key = "lobby_corridor:test1234"
    redis.data[key] = json.dumps(
        create_corridor_lobby()
    )

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        await service.join_lobby("test1234", 1, "Player1")

    data = json.loads(redis.data[key])
    assert len(data["players"]) == 1


# Нельзя выбрать команду в режиме Коридор
@pytest.mark.asyncio
async def test_select_team_in_corridor_is_rejected(redis):
    service = LobbyService()

    key = "lobby_corridor:test1234"
    redis.data[key] = json.dumps(
        create_corridor_lobby()
    )

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        with pytest.raises(LobbyForbiddenError):
            await service.select_team(
                "test1234", 1, "Player1", Team.AZURE
            )


# Нельзя выбрать заполненную команду
@pytest.mark.asyncio
async def test_select_full_team_is_rejected(redis):
    service = LobbyService()

    data = create_clash_lobby()
    data["teams"]["azure"] = [
        {"user_id": 2, "nickname": "Player2"}
    ]

    redis.data["lobby_clash:test1234"] = json.dumps(data)

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        with pytest.raises(TeamFullError):
            await service.select_team(
                "test1234", 1, "Player1", Team.AZURE
            )


# Пользователь не должен состоять одновременно
# в двух командах
@pytest.mark.asyncio
async def test_switch_team_removes_old_membership(redis):
    service = LobbyService()

    data = create_clash_lobby()
    data["unassigned"] = []
    data["teams"]["azure"] = [
        {"user_id": 1, "nickname": "Player1"}
    ]

    redis.data["lobby_clash:test1234"] = json.dumps(data)

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        await service.select_team(
            "test1234", 1, "Player1", Team.RUBY
        )

    result = json.loads(
        redis.data["lobby_clash:test1234"]
    )

    assert len(result["teams"]["azure"]) == 0
    assert len(result["teams"]["ruby"]) == 1


# Нельзя исключить самого себя из лобби
@pytest.mark.asyncio
async def test_creator_cannot_kick_self(redis):
    service = LobbyService()

    redis.data["lobby_corridor:test1234"] = json.dumps(
        create_corridor_lobby()
    )

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        with pytest.raises(LobbyForbiddenError):
            await service.kick_player(
                "test1234", 1, 1
            )


# Нельзя запустить матч, если лобби не заполнено
@pytest.mark.asyncio
async def test_start_countdown_with_empty_slots(redis):
    service = LobbyService()

    redis.data["lobby_corridor:test1234"] = json.dumps(
        create_corridor_lobby()
    )

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        from server.exceptions.match import LobbyNotReadyError

        with pytest.raises(LobbyNotReadyError):
            await service.start_countdown(
                "test1234", 1
            )


# После отмены обратного отсчета
# лобби возвращается в состояние ожидания
@pytest.mark.asyncio
async def test_cancel_countdown_returns_waiting_status(redis):
    service = LobbyService()

    data = create_corridor_lobby(
        players=[
            {"user_id": 1, "nickname": "P1"},
            {"user_id": 2, "nickname": "P2"},
        ],
        status="countdown"
    )

    redis.data["lobby_corridor:test1234"] = json.dumps(data)

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        result = await service.cancel_countdown(
            "test1234", 1
        )

    assert result.status == LobbyStatus.WAITING
    assert result.countdown_ends_at is None


# После ухода последнего участника
# лобби должно удаляться
@pytest.mark.asyncio
async def test_empty_lobby_is_deleted(redis):
    service = LobbyService()

    key = "lobby_corridor:test1234"
    data = create_corridor_lobby()
    redis.data[key] = json.dumps(data)

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        await service.remove_player("test1234", 1)

    assert key not in redis.data


# Лобби с обратным отсчетом
# не должно отображаться в списке ожидания
@pytest.mark.asyncio
async def test_countdown_lobby_not_in_waiting_list(redis):
    service = LobbyService()

    redis.data["lobby_corridor:test1234"] = json.dumps(
        create_corridor_lobby(status="countdown")
    )

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        result = await service.list_lobbies()

    assert len(result) == 0


# Присоединение к лобби во время обратного отсчета запрещено
@pytest.mark.asyncio
async def test_join_lobby_during_countdown_is_rejected(redis):
    service = LobbyService()

    key = "lobby_corridor:test1234"
    redis.data[key] = json.dumps(
        create_corridor_lobby(
            players=[
                {"user_id": 1, "nickname": "P1"},
                {"user_id": 2, "nickname": "P2"},
            ],
            status="countdown"
        )
    )

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        with pytest.raises(Exception):
            await service.join_lobby(
                "test1234", 3, "P3"
            )

    data = json.loads(redis.data[key])
    assert len(data["players"]) == 2


# Посторонний пользователь не может выбрать команду
@pytest.mark.asyncio
async def test_outsider_cannot_select_team(redis):
    service = LobbyService()

    data = create_clash_lobby()
    redis.data["lobby_clash:test1234"] = json.dumps(data)

    with patch(
        "server.services.lobby_service.get_redis",
        return_value=redis
    ):
        with pytest.raises(Exception):
            await service.select_team(
                "test1234", 999, "Guest", Team.AZURE
            )

    result = json.loads(
        redis.data["lobby_clash:test1234"]
    )

    assert all(
        p["user_id"] != 999
        for p in result["teams"]["azure"]
    )
