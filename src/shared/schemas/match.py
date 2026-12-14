from typing import Literal

from pydantic import Field

from shared.corridor import Orientation
from shared.enums.lobby import LobbyFormat, LobbyMode
from shared.schemas.base import BaseSchema


class WallSchema(BaseSchema):
    x: int = Field(ge=0, le=7)
    y: int = Field(ge=0, le=7)
    orientation: Orientation


class CorridorPlayerState(BaseSchema):
    user_id: int
    nickname: str
    seat: int
    x: int
    y: int
    walls_left: int
    color: str
    active: bool = True
    missed_turns: int = 0


class CorridorMatchState(BaseSchema):
    id: str
    format: LobbyFormat
    status: Literal["active", "finished"] = "active"
    players: list[CorridorPlayerState]
    walls: list[WallSchema] = Field(default_factory=list)
    current_turn_user_id: int
    turn_deadline: float
    winner_user_id: int | None = None
    win_reason: str | None = None


# --- Сервер -> Клиент ---
class MatchStartedMessage(BaseSchema):
    type: Literal["match_started"] = "match_started"
    match_id: str
    mode: LobbyMode


class MatchStateMessage(BaseSchema):
    type: Literal["match_state"] = "match_state"
    match: CorridorMatchState


# --- Клиент -> Сервер ---
class StartMatchMessage(BaseSchema):
    type: Literal["start_match"] = "start_match"


class MovePawnMessage(BaseSchema):
    type: Literal["move_pawn"] = "move_pawn"
    x: int = Field(ge=0, le=8)
    y: int = Field(ge=0, le=8)


class PlaceWallMessage(BaseSchema):
    type: Literal["place_wall"] = "place_wall"
    x: int = Field(ge=0, le=7)
    y: int = Field(ge=0, le=7)
    orientation: Orientation


class SurrenderMatchMessage(BaseSchema):
    type: Literal["surrender_match"] = "surrender_match"


class CancelStartMessage(BaseSchema):
    type: Literal["cancel_start"] = "cancel_start"