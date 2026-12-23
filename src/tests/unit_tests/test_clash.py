import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from server.exceptions.match import InvalidMoveError
from server.services.match_service import MatchService
from shared.enums.lobby import Team

EMPTY = 0
AZURE_IDX = 1
RUBY_IDX = 2

ARENA_W = 16
ARENA_H = 16


def cell_index(x, y):
    return y * ARENA_W + x


def make_clash_state():
    state = MagicMock()
    state.id = "match123"
    state.mode = "clash"
    state.format = "1x1"
    state.status = "active"
    state.current_turn_user_id = 1
    state.board = bytearray(ARENA_W * ARENA_H)

    state.bases = {
        "azure": [
            [(0, 0), (1, 0), (0, 1), (1, 1)],
            [(0, 14), (1, 14), (0, 15), (1, 15)],
        ],
        "ruby": [
            [(14, 0), (15, 0), (14, 1), (15, 1)],
            [(14, 14), (15, 14), (14, 15), (15, 15)],
        ],
    }
    state.bases_destroyed = {
        "azure": [False, False],
        "ruby": [False, False],
    }
    state.power_ups = {}

    p1 = MagicMock()  # игрок команды AZURE
    p1.user_id = 1
    p1.nickname = "Player1"
    p1.team = "azure"
    p1.active = True

    p2 = MagicMock()  # игрок команды RUBY
    p2.user_id = 2
    p2.nickname = "Player2"
    p2.team = "ruby"
    p2.active = True

    state.players = [p1, p2]
    for p in state.players:
        p.match = state

    return state


# Б37 (ФТ 8.1) [негативный]
# place_pixel запрещает размещение пикселя в клетке, не граничащей
# с территорией команды игрока и не являющейся ее активной базой
@pytest.mark.asyncio
async def test_place_pixel_far_from_territory_is_rejected():
    service = MatchService()
    state = make_clash_state()
    service.get_match = AsyncMock(return_value=state)

    x, y = 8, 8

    with pytest.raises(InvalidMoveError):
        await service.place_pixel("match123", 1, x, y)

    assert state.board[cell_index(x, y)] == EMPTY


# Б38 (ФТ 8.2) [позитивный]
# place_pixel, захватывающий все клетки базы противника,
# помечает базу как уничтоженную
@pytest.mark.asyncio
async def test_capturing_enemy_base_marks_it_destroyed():
    service = MatchService()
    state = make_clash_state()

    base = state.bases["ruby"][0]
    last_cell = base[-1]
    for (bx, by) in base[:-1]:
        state.board[cell_index(bx, by)] = AZURE_IDX

    service.get_match = AsyncMock(return_value=state)

    redis = AsyncMock()
    manager_mock = MagicMock()
    manager_mock.broadcast = AsyncMock()

    with patch(
        "server.services.match_service.get_redis",
        return_value=redis
    ), patch(
        "server.services.match_service.manager",
        manager_mock
    ):
        await service.place_pixel("match123", 1, *last_cell)

    assert state.bases_destroyed["ruby"][0] is True

    redis.set.assert_awaited()

    manager_mock.broadcast.assert_awaited()


# Б39 (ФТ 8.3) [позитивный]
# check_victory фиксирует победу команды при полном закрашивании арены
def test_check_victory_full_arena_painted():
    state = make_clash_state()

    for i in range(len(state.board)):
        state.board[i] = AZURE_IDX

    result = check_victory(state)

    assert result is not None
    assert result == Team.AZURE


# Б40 (ФТ 8.4) [позитивный]
# check_victory фиксирует победу команды при уничтожении обеих баз противника
def test_check_victory_both_enemy_bases_destroyed():
    state = make_clash_state()

    state.bases_destroyed["ruby"] = [True, True]

    result = check_victory(state)

    assert result == Team.AZURE


# Б41 (ФТ 8.5) [позитивный]
# check_victory фиксирует поражение команды при потере ею обеих баз
def test_check_victory_loses_after_losing_both_bases():
    state = make_clash_state()

    state.bases_destroyed["azure"] = [True, True]

    result = check_victory(state)

    assert result == Team.RUBY


# Б42 (ФТ 8.6) [позитивный]
# take_power_up возвращает тип усилителя при закрашивании клетки,
# на которой расположен усилитель
def test_take_power_up_returns_kind():
    state = make_clash_state()

    state.power_ups = {(3, 3): "boost"}
    player = state.players[0]

    result = take_power_up(3, 3, player)

    assert result == "boost"
    # клетка усилителя считается подобранной
    assert (3, 3) not in state.power_ups 