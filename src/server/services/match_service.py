import asyncio
import json
import random
import time
import uuid

from server.core.redis import get_redis
from server.exceptions.lobby import LobbyForbiddenError
from server.exceptions.match import (
    InvalidMoveError,
    LobbyNotReadyError,
    MatchForbiddenError,
    MatchNotFoundError,
    NotYourTurnError,
)
from server.services.lobby_service import lobby_service
from server.wbsockets.manager import manager, room_key
from shared.corridor import (
    PLAYER_COLORS,
    START_POSITIONS,
    Wall,
    can_place_wall,
    get_valid_pawn_moves,
    initial_walls_per_player,
    is_goal_reached,
)
from shared.enums.lobby import LobbyMode
from shared.enums.ws import WsChannel
from shared.schemas.match import (
    CorridorMatchState,
    CorridorPlayerState,
    MatchStateMessage,
    WallSchema,
)

MATCH_PREFIX = "match:corridor:"
MATCH_ACTIVE_TTL = 60 * 60
MATCH_FINISHED_TTL = 30
TURN_SECONDS = 30
MAX_MISSED_TURNS = 2


def _match_key(match_id: str) -> str:
    return f"{MATCH_PREFIX}{match_id}"


class MatchService:
    def __init__(self) -> None:
        self._turn_tasks: dict[str, asyncio.Task] = {}

    async def start_from_lobby(self, lobby_id: str, requester_id: int) -> CorridorMatchState:
        lobby = await lobby_service.get_lobby(lobby_id)
        if lobby.creator_id != requester_id:
            raise LobbyForbiddenError
        if lobby.mode != LobbyMode.CORRIDOR:
            raise LobbyNotReadyError(reason="Столкновения еще нет...")

        players = lobby.players or []
        if len(players) != lobby.max_players:
            raise LobbyNotReadyError(
                reason=f"Для старта нужно {lobby.max_players} участников"
            )

        shuffled = list(players)
        random.shuffle(shuffled)
        walls_count = initial_walls_per_player(len(shuffled))

        player_states: list[CorridorPlayerState] = []
        for seat, p in enumerate(shuffled):
            sx, sy = START_POSITIONS[seat]
            player_states.append(
                CorridorPlayerState(
                    user_id=p.user_id,
                    nickname=p.nickname,
                    seat=seat,
                    x=sx,
                    y=sy,
                    walls_left=walls_count,
                    color=PLAYER_COLORS[seat],
                    active=True,
                    missed_turns=0,
                )
            )

        match_id = uuid.uuid4().hex[:8]
        first_player = player_states[0]
        state = CorridorMatchState(
            id=match_id,
            format=lobby.format,
            status="active",
            players=player_states,
            walls=[],
            current_turn_user_id=first_player.user_id,
            turn_deadline=time.time() + TURN_SECONDS,
            turn_seconds=TURN_SECONDS,
        )

        await self._save_state(state)
        await lobby_service.delete_lobby(lobby.mode, lobby_id)
        self._schedule_turn_timer(match_id, TURN_SECONDS)
        return state

    async def get_match(self, match_id: str) -> CorridorMatchState:
        raw = await get_redis().get(_match_key(match_id))
        if raw is None:
            raise MatchNotFoundError
        return CorridorMatchState.model_validate_json(raw)

    async def move_pawn(self, match_id: str, user_id: int, x: int, y: int) -> CorridorMatchState:
        state = await self.get_match(match_id)
        player = self._require_turn(state, user_id)

        pawns = self._active_pawns(state)
        h_walls, v_walls = self._wall_sets(state)
        valid_moves = get_valid_pawn_moves(player.seat, pawns, h_walls, v_walls)

        if (x, y) not in valid_moves:
            raise InvalidMoveError(reason="Недопустимый ход")

        player.x = x
        player.y = y
        player.missed_turns = 0

        if is_goal_reached(player.seat, x, y):
            return await self._finish_match(state, winner_id=player.user_id, reason="Игрок достиг противоположного края поля!")

        return await self._advance_turn(state)

    async def place_wall(
        self, match_id: str, user_id: int, x: int, y: int, orientation: str
    ) -> CorridorMatchState:
        state = await self.get_match(match_id)
        player = self._require_turn(state, user_id)

        if player.walls_left <= 0:
            raise InvalidMoveError(reason="У вас не осталось стен")

        pawns = self._active_pawns(state)
        h_walls, v_walls = self._wall_sets(state)
        wall = Wall(x=x, y=y, orientation=orientation)

        if not can_place_wall(wall, pawns, h_walls, v_walls):
            raise InvalidMoveError(reason="Нельзя установить здесь стену")

        player.walls_left -= 1
        player.missed_turns = 0
        state.walls.append(WallSchema(x=x, y=y, orientation=orientation))
        return await self._advance_turn(state)

    async def remove_player(self, match_id: str, user_id: int) -> CorridorMatchState | None:
        try:
            state = await self.get_match(match_id)
        except MatchNotFoundError:
            return None

        if state.status == "finished":
            return state

        target = next((p for p in state.players if p.user_id == user_id and p.active), None)
        if target is None:
            return state

        target.active = False
        active_players = [p for p in state.players if p.active]

        if len(active_players) <= 1:
            winner = active_players[0] if active_players else None
            return await self._finish_match(
                state,
                winner_id=winner.user_id if winner else None,
                reason="Соперники покинули матч",
            )

        if state.current_turn_user_id == user_id:
            return await self._advance_turn(state)

        await self._save_state(state)
        return state

    def _require_turn(self, state: CorridorMatchState, user_id: int) -> CorridorPlayerState:
        if state.status != "active":
            raise InvalidMoveError(reason="Матч уже завершен")
        player = next((p for p in state.players if p.user_id == user_id and p.active), None)
        if player is None:
            raise MatchForbiddenError
        if state.current_turn_user_id != user_id:
            raise NotYourTurnError
        return player

    def _active_pawns(self, state: CorridorMatchState) -> dict[int, tuple[int, int]]:
        return {p.seat: (p.x, p.y) for p in state.players if p.active}

    def _wall_sets(self, state: CorridorMatchState) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
        h_walls = {(w.x, w.y) for w in state.walls if w.orientation == "H"}
        v_walls = {(w.x, w.y) for w in state.walls if w.orientation == "V"}
        return h_walls, v_walls

    async def _advance_turn(self, state: CorridorMatchState) -> CorridorMatchState:
        active_sorted = sorted([p for p in state.players if p.active], key=lambda p: p.seat)
        if len(active_sorted) <= 1:
            winner = active_sorted[0] if active_sorted else None
            return await self._finish_match(
                state,
                winner_id=winner.user_id if winner else None,
                reason="Не осталось соперников",
            )

        current_seat = next(
            (p.seat for p in state.players if p.user_id == state.current_turn_user_id),
            -1,
        )
        next_player = next((p for p in active_sorted if p.seat > current_seat), active_sorted[0])

        state.current_turn_user_id = next_player.user_id
        state.turn_deadline = time.time() + TURN_SECONDS
        await self._save_state(state)
        self._schedule_turn_timer(state.id, TURN_SECONDS)
        return state

    async def _finish_match(
        self, state: CorridorMatchState, winner_id: int | None, reason: str
    ) -> CorridorMatchState:
        state.status = "finished"
        state.winner_user_id = winner_id
        state.win_reason = reason
        self._cancel_turn_timer(state.id)
        await get_redis().set(
            _match_key(state.id),
            state.model_dump_json(),
            ex=MATCH_FINISHED_TTL,
        )
        return state

    async def _save_state(self, state: CorridorMatchState) -> None:
        await get_redis().set(
            _match_key(state.id),
            state.model_dump_json(),
            ex=MATCH_ACTIVE_TTL,
        )

    def _schedule_turn_timer(self, match_id: str, delay: float) -> None:
        self._cancel_turn_timer(match_id)
        self._turn_tasks[match_id] = asyncio.create_task(self._turn_timeout(match_id, delay))

    def _cancel_turn_timer(self, match_id: str) -> None:
        task = self._turn_tasks.pop(match_id, None)
        if task is not None and task is not asyncio.current_task() and not task.done():
            task.cancel()

    async def _turn_timeout(self, match_id: str, delay: float) -> None:
        try:
            await asyncio.sleep(delay)
            state = await self.get_match(match_id)
            if state.status != "active":
                return
            current = next(
                (p for p in state.players if p.user_id == state.current_turn_user_id and p.active),
                None,
            )
            if current is None:
                updated = await self._advance_turn(state)
            else:
                current.missed_turns += 1
                if current.missed_turns >= MAX_MISSED_TURNS:
                    updated = await self.remove_player(match_id, current.user_id)
                else:
                    updated = await self._advance_turn(state)

            if updated is not None:
                room = room_key(WsChannel.MATCH, match_id)
                await manager.broadcast(room, MatchStateMessage(match=updated).model_dump())
        except asyncio.CancelledError:
            pass
        except MatchNotFoundError:
            pass


match_service = MatchService()