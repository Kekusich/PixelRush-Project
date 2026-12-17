import json
import uuid
import time

from random import choice
from server.core.redis import get_redis
from server.exceptions.lobby import (
    LobbyForbiddenError,
    LobbyFullError,
    LobbyNotFoundError,
    TeamFullError,
)
from shared.enums.lobby import LobbyFormat, LobbyMode, LobbyStatus, Team
from shared.schemas.lobby import (
    CreateLobbyRequest,
    LobbyListItem,
    LobbyPlayer,
    LobbyStateResponse,
)
from server.settings import settings
from server.exceptions.match import LobbyNotReadyError

CLASH_PREFIX = "lobby_clash:"
CORRIDOR_PREFIX = "lobby_corridor:"

MAX_PLAYERS_BY_FORMAT: dict[LobbyFormat, int] = {
    LobbyFormat.ONE_VS_ONE: 2,
    LobbyFormat.TWO_VS_TWO: 4,
    LobbyFormat.DUEL: 2,
    LobbyFormat.FFA: 4,
}

COUNTDOWN_SECONDS = 5


def _max_players(fmt: LobbyFormat) -> int:
    return MAX_PLAYERS_BY_FORMAT[fmt]

def _lobby_key(mode: LobbyMode, lobby_id: str) -> str:
    prefix = CLASH_PREFIX if mode == LobbyMode.CLASH else CORRIDOR_PREFIX
    return f"{prefix}{lobby_id}"


class LobbyService:
    async def _find_raw_lobby(self, lobby_id: str) -> tuple[str, dict]:
        redis = get_redis()
        for mode in (LobbyMode.CLASH, LobbyMode.CORRIDOR):
            key = _lobby_key(mode, lobby_id)
            raw = await redis.get(key)
            if raw is not None:
                return key, json.loads(raw)
        raise LobbyNotFoundError

    def _all_players(self, data: dict) -> list[dict]:
        if data["mode"] == LobbyMode.CLASH:
            players = list(data.get("unassigned", []))
            for team_players in data["teams"].values():
                players.extend(team_players)
            return players
        return list(data.get("players", []))

    def _to_state_response(self, lobby_id: str, data: dict) -> LobbyStateResponse:
        mode = LobbyMode(data["mode"])
        fmt = LobbyFormat(data["format"])
        max_players = _max_players(fmt)

        if mode == LobbyMode.CLASH:
            teams = {
                Team.AZURE: [LobbyPlayer(**p) for p in data["teams"].get(Team.AZURE, [])],
                Team.RUBY: [LobbyPlayer(**p) for p in data["teams"].get(Team.RUBY, [])],
            }
            unassigned = [LobbyPlayer(**p) for p in data.get("unassigned", [])]
            current_players = len(unassigned) + len(teams[Team.AZURE]) + len(teams[Team.RUBY])

            return LobbyStateResponse(
                id=lobby_id,
                mode=mode,
                format=fmt,
                creator_id=data["creator_id"],
                status=LobbyStatus(data["status"]),
                max_players=max_players,
                current_players=current_players,
                teams=teams,
                unassigned=unassigned,
                countdown_ends_at=data.get("countdown_ends_at")
            )

        players = [LobbyPlayer(**p) for p in data.get("players", [])]
        return LobbyStateResponse(
            id=lobby_id,
            mode=mode,
            format=fmt,
            creator_id=data["creator_id"],
            status=LobbyStatus(data["status"]),
            max_players=max_players,
            current_players=len(players),
            players=players,
            countdown_ends_at=data.get("countdown_ends_at")
        )

    async def _save_or_cleanup(self, key: str, data: dict) -> LobbyStateResponse | None:
        redis = get_redis()
        remaining = self._all_players(data)

        if not remaining:
            await redis.delete(key)
            return None

        if all(p["user_id"] != data["creator_id"] for p in remaining):
            new_creator = choice(remaining)
            data["creator_id"] = new_creator["user_id"]
            data["creator_nickname"] = new_creator["nickname"]

        await redis.set(key, json.dumps(data), ex=settings.LOBBY_TTL_SECONDS)
        lobby_id = key.split(":", 1)[1]
        return self._to_state_response(lobby_id, data)

    def _detach_player(self, data: dict, user_id: int) -> None:
        if data["mode"] == LobbyMode.CLASH:
            data["unassigned"] = [p for p in data.get("unassigned", []) if p["user_id"] != user_id]
            for team_key in (Team.AZURE.value, Team.RUBY.value):
                data["teams"][team_key] = [p for p in data["teams"][team_key] if p["user_id"] != user_id]
        else:
            data["players"] = [p for p in data.get("players", []) if p["user_id"] != user_id]

    async def _leave_all_lobbies(self, user_id: int, exclude_lobby_id: str | None = None) -> None:
        redis = get_redis()
        for pattern in (f"{CLASH_PREFIX}*", f"{CORRIDOR_PREFIX}*"):
            async for key in redis.scan_iter(match=pattern):
                raw = await redis.get(key)
                if raw is None:
                    continue
                data = json.loads(raw)
                if exclude_lobby_id and data.get("id") == exclude_lobby_id:
                    continue
                if any(p["user_id"] == user_id for p in self._all_players(data)):
                    self._detach_player(data, user_id)
                    await self._save_or_cleanup(key, data)

    async def create_lobby(self, payload: CreateLobbyRequest, user_id: int, nickname: str) -> LobbyStateResponse:
        await self._leave_all_lobbies(user_id)

        redis = get_redis()
        lobby_uid = uuid.uuid4().hex[:8]
        creator = {"user_id": user_id, "nickname": nickname}

        if payload.mode == LobbyMode.CLASH:
            data = {
                "id": lobby_uid,
                "mode": payload.mode.value,
                "format": payload.format.value,
                "creator_id": user_id,
                "creator_nickname": nickname,
                "status": LobbyStatus.WAITING.value,
                "teams": {
                    Team.AZURE.value: [],
                    Team.RUBY.value: [],
                },
                "unassigned": [creator],
                "countdown_ends_at": None,
            }
        else:
            data = {
                "id": lobby_uid,
                "mode": payload.mode.value,
                "format": payload.format.value,
                "creator_id": user_id,
                "creator_nickname": nickname,
                "status": LobbyStatus.WAITING.value,
                "players": [creator],
                "countdown_ends_at": None,
            }

        key = _lobby_key(payload.mode, lobby_uid)
        await redis.set(key, json.dumps(data), ex=settings.LOBBY_TTL_SECONDS)
        return self._to_state_response(lobby_uid, data)

    async def delete_lobby(self, mode: LobbyMode, lobby_id: str) -> None:
        await get_redis().delete(_lobby_key(mode, lobby_id))

    async def list_lobbies(self, mode: LobbyMode | None = None, fmt: LobbyFormat | None = None) -> list[LobbyListItem]:
        redis = get_redis()
        patterns = []
        if mode in (None, LobbyMode.CLASH):
            patterns.append(f"{CLASH_PREFIX}*")
        if mode in (None, LobbyMode.CORRIDOR):
            patterns.append(f"{CORRIDOR_PREFIX}*")

        items: list[LobbyListItem] = []
        for pattern in patterns:
            async for key in redis.scan_iter(match=pattern):
                raw = await redis.get(key)
                if raw is None:
                    continue
                data = json.loads(raw)
                lobby_fmt = LobbyFormat(data["format"])
                if fmt is not None and lobby_fmt != fmt:
                    continue
                if data["status"] != LobbyStatus.WAITING.value:
                    continue

                current_p = len(self._all_players(data))
                max_p = _max_players(lobby_fmt)
                items.append(
                    LobbyListItem(
                        id=data["id"],
                        mode=LobbyMode(data["mode"]),
                        format=lobby_fmt,
                        creator_nickname=data.get("creator_nickname", "Player"),
                        status=LobbyStatus(data["status"]),
                        current_players=current_p,
                        max_players=max_p,
                    )
                )
        return items

    async def get_lobby(self, lobby_id: str) -> LobbyStateResponse:
        _, data = await self._find_raw_lobby(lobby_id)
        return self._to_state_response(lobby_id, data)

    async def join_lobby(self, lobby_id: str, user_id: int, nickname: str) -> LobbyStateResponse:
        await self._leave_all_lobbies(user_id, exclude_lobby_id=lobby_id)

        key, data = await self._find_raw_lobby(lobby_id)
        user_ids = [p["user_id"] for p in self._all_players(data)]

        if user_id in user_ids:
            return self._to_state_response(lobby_id, data)

        fmt = LobbyFormat(data["format"])
        if len(user_ids) >= _max_players(fmt):
            raise LobbyFullError

        player = {"user_id": user_id, "nickname": nickname}
        if data["mode"] == LobbyMode.CLASH:
            data.setdefault("unassigned", []).append(player)
        else:
            data.setdefault("players", []).append(player)

        await get_redis().set(key, json.dumps(data), ex=settings.LOBBY_TTL_SECONDS)
        return self._to_state_response(lobby_id, data)

    async def select_team(self, lobby_id: str, user_id: int, nickname: str, team: Team) -> LobbyStateResponse:
        key, data = await self._find_raw_lobby(lobby_id)
        if data["mode"] != LobbyMode.CLASH:
            raise LobbyForbiddenError
        
        if all(p["user_id"] != user_id for p in self._all_players(data)):
            raise LobbyForbiddenError

        fmt = LobbyFormat(data["format"])
        team_capacity = _max_players(fmt) // 2
        current_team_list = data["teams"][team.value]

        if any(p["user_id"] == user_id for p in current_team_list):
            return self._to_state_response(lobby_id, data)

        if len(current_team_list) >= team_capacity:
            raise TeamFullError

        self._detach_player(data, user_id)
        data["teams"][team.value].append({"user_id": user_id, "nickname": nickname})
        await get_redis().set(key, json.dumps(data), ex=settings.LOBBY_TTL_SECONDS)
        return self._to_state_response(lobby_id, data)

    async def remove_player(self, lobby_id: str, target_user_id: int) -> LobbyStateResponse | None:
        try:
            key, data = await self._find_raw_lobby(lobby_id)
        except LobbyNotFoundError:
            return None

        self._detach_player(data, target_user_id)
        data["status"] = LobbyStatus.WAITING.value
        data["countdown_ends_at"] = None
        return await self._save_or_cleanup(key, data)

    async def kick_player(
        self, lobby_id: str, requester_id: int, target_user_id: int
    ) -> LobbyStateResponse | None:
        _, data = await self._find_raw_lobby(lobby_id)
        if data["creator_id"] != requester_id or requester_id == target_user_id:
            raise LobbyForbiddenError
        return await self.remove_player(lobby_id, target_user_id)

    async def start_countdown(self, lobby_id: str, requester_id: int) -> LobbyStateResponse:
        key, data = await self._find_raw_lobby(lobby_id)
        if data["creator_id"] != requester_id:
            raise LobbyForbiddenError
        if data["status"] == LobbyStatus.COUNTDOWN.value:
            return self._to_state_response(lobby_id, data)

        fmt = LobbyFormat(data["format"])
        players = self._all_players(data)
        if len(players) != _max_players(fmt):
            raise LobbyNotReadyError(reason=f"Для старта нужно {_max_players(fmt)} участников")

        if data["mode"] == LobbyMode.CLASH.value:
            if data.get("unassigned"):
                raise LobbyNotReadyError(reason="Не все игроки выбрали команду")

        data["status"] = LobbyStatus.COUNTDOWN.value
        data["countdown_ends_at"] = time.time() + COUNTDOWN_SECONDS
        await get_redis().set(key, json.dumps(data), ex=settings.LOBBY_TTL_SECONDS)
        return self._to_state_response(lobby_id, data)

    async def cancel_countdown(self, lobby_id: str, requester_id: int | None = None) -> LobbyStateResponse:
        key, data = await self._find_raw_lobby(lobby_id)
        if requester_id is not None and data["creator_id"] != requester_id:
            raise LobbyForbiddenError
        data["status"] = LobbyStatus.WAITING.value
        data["countdown_ends_at"] = None
        await get_redis().set(key, json.dumps(data), ex=settings.LOBBY_TTL_SECONDS)
        return self._to_state_response(lobby_id, data)

lobby_service = LobbyService()