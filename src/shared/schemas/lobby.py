from typing import Literal

from pydantic import Field, model_validator

from shared.enums.lobby import LobbyFormat, LobbyMode, LobbyStatus, TeamColor
from shared.schemas.base import BaseSchema


class LobbyPlayer(BaseSchema):
    user_id: int
    nickname: str


class CreateLobbyRequest(BaseSchema):
    mode: LobbyMode
    format: LobbyFormat

    @model_validator(mode="after")
    def validate_mode_and_format(self) -> "CreateLobbyRequest":
        clash_formats = {LobbyFormat.ONE_VS_ONE, LobbyFormat.TWO_VS_TWO}
        corridor_formats = {LobbyFormat.DUEL, LobbyFormat.FFA}

        if self.mode == LobbyMode.CLASH and self.format not in clash_formats:
            raise ValueError("Для режима 'Столкновение' доступны только форматы 1x1 и 2x2")
        if self.mode == LobbyMode.CORRIDOR and self.format not in corridor_formats:
            raise ValueError("Для режима 'Коридор' доступны только форматы 2p и 4p")
        return self


class LobbyStateResponse(BaseSchema):
    id: str
    mode: LobbyMode
    format: LobbyFormat
    creator_id: int
    status: LobbyStatus = LobbyStatus.WAITING
    max_players: int
    current_players: int
    teams: dict[TeamColor, list[LobbyPlayer]] | None = None
    unassigned: list[LobbyPlayer] = Field(default_factory=list)
    players: list[LobbyPlayer] | None = None
    countdown_ends_at: float | None = None


class LobbyListItem(BaseSchema):
    id: str
    mode: LobbyMode
    format: LobbyFormat
    creator_nickname: str
    status: LobbyStatus
    current_players: int
    max_players: int


# --- WebSocket-сообщения (Сервер -> Клиент) ---
class LobbyStateMessage(BaseSchema):
    type: Literal["lobby_state"] = "lobby_state"
    lobby: LobbyStateResponse


class KickedFromLobbyMessage(BaseSchema):
    type: Literal["kicked_from_lobby"] = "kicked_from_lobby"
    lobby_id: str
    reason: str = "Создатель исключил вас из лобби"


# --- WebSocket-сообщения (Клиент -> Сервер) ---
class SelectTeamMessage(BaseSchema):
    type: Literal["select_team"] = "select_team"
    team: TeamColor


class KickPlayerMessage(BaseSchema):
    type: Literal["kick_player"] = "kick_player"
    target_user_id: int


class StartMatchMessage(BaseSchema):
    type: Literal["start_match"] = "start_match"