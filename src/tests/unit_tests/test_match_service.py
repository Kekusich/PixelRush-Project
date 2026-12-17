
import pytest
from unittest.mock import AsyncMock, MagicMock

from server.services.match_service import MatchService
from server.exceptions.match import (
    InvalidMoveError,
    MatchForbiddenError,
    NotYourTurnError,
)


def make_state():
    state = MagicMock()
    state.id = "match123"
    state.status = "active"
    state.current_turn_user_id = 1

    p1 = MagicMock()
    p1.user_id = 1
    p1.seat = 0
    p1.active = True
    p1.walls_left = 10
    p1.missed_turns = 0

    p2 = MagicMock()
    p2.user_id = 2
    p2.seat = 1
    p2.active = True
    p2.walls_left = 10
    p2.missed_turns = 0

    state.players = [p1, p2]
    state.walls = []

    return state


# Игрок не может ходить, если сейчас не его очередь
def test_player_cannot_move_out_of_turn():
    service = MatchService()
    state = make_state()

    with pytest.raises(NotYourTurnError):
        service._require_turn(state, 2)


# Неучастник матча не может совершать ходы
def test_non_player_cannot_move():
    service = MatchService()
    state = make_state()

    with pytest.raises(MatchForbiddenError):
        service._require_turn(state, 999)


# Нельзя выполнять ходы в завершенном матче
def test_move_in_finished_match_is_rejected():
    service = MatchService()
    state = make_state()
    state.status = "finished"

    with pytest.raises(InvalidMoveError):
        service._require_turn(state, 1)


# Система должна учитывать только активных игроков
def test_active_pawns_excludes_inactive_players():
    service = MatchService()
    state = make_state()

    state.players[1].active = False

    pawns = service._active_pawns(state)

    assert pawns == {0: (0, 0)} or (
        len(pawns) == 1 and 0 in pawns
    )


# Стены должны правильно разделяться
# по горизонтальной и вертикальной ориентации
def test_wall_sets_are_separated():
    service = MatchService()
    state = make_state()

    h = MagicMock()
    h.x, h.y, h.orientation = 2, 3, "H"

    v = MagicMock()
    v.x, v.y, v.orientation = 4, 5, "V"

    state.walls = [h, v]

    horizontal, vertical = service._wall_sets(state)

    assert horizontal == {(2, 3)}
    assert vertical == {(4, 5)}



# При отключении одного из двух игроков
# матч должен завершиться победой оставшегося игрока
@pytest.mark.asyncio
async def test_removed_current_player_finishes_match():
    service = MatchService()
    state = make_state()

    state.players[0].active = False

    service._finish_match = AsyncMock(
        side_effect=lambda state, winner_id, reason: state
    )

    result = await service._advance_turn(state)

    service._finish_match.assert_awaited_once()

    kwargs = service._finish_match.await_args.kwargs

    assert kwargs["winner_id"] == 2
    assert result is state



# Если у игрока закончились стены,
# установка новой стены запрещена
@pytest.mark.asyncio
async def test_cannot_place_wall_without_remaining_walls(monkeypatch):
    service = MatchService()
    state = make_state()
    state.players[0].walls_left = 0

    service.get_match = AsyncMock(return_value=state)

    with pytest.raises(InvalidMoveError):
        await service.place_wall(
            "match123", 1, 3, 3, "H"
        )


# После достижения финиша
# матч должен завершиться победой игрока
@pytest.mark.asyncio
async def test_winner_finishes_match(monkeypatch):
    service = MatchService()
    state = make_state()

    service.get_match = AsyncMock(return_value=state)
    service._active_pawns = MagicMock(
        return_value={0: (4, 1), 1: (4, 4)}
    )
    service._wall_sets = MagicMock(
        return_value=(set(), set())
    )

    service._finish_match = AsyncMock(
        side_effect=lambda state, winner_id, reason: state
    )

    from server.services import match_service as module

    monkeypatch.setattr(
        module, "get_valid_pawn_moves",
        lambda *args: {(4, 0)}
    )

    monkeypatch.setattr(
        module, "is_goal_reached",
        lambda seat, x, y: seat == 0 and y == 0
    )

    result = await service.move_pawn(
        "match123", 1, 4, 0
    )

    service._finish_match.assert_awaited_once()
    assert result is state
