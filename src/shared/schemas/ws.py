from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from shared.schemas.base import BaseSchema
from shared.schemas.canvas import PlacePixelMessage
from shared.schemas.lobby import (
    KickPlayerMessage,
    SelectTeamMessage,
)
from shared.schemas.match import (
    MovePawnMessage,
    PlaceWallMessage,
    StartMatchMessage,
    SurrenderMatchMessage,
    CancelStartMessage
)


# --- Сервер -> клиент ---
class WsUserInfo(BaseSchema):
    user_id: int
    nickname: str


class ConnectedMessage(BaseSchema):
    type: Literal["connected"] = "connected"
    channel: str
    user: WsUserInfo


class PongMessage(BaseSchema):
    type: Literal["pong"] = "pong"


class ErrorMessage(BaseSchema):
    type: Literal["error"] = "error"
    code: str
    message: str


class UserJoinedMessage(BaseSchema):
    type: Literal["user_joined"] = "user_joined"
    user: WsUserInfo


class UserLeftMessage(BaseSchema):
    type: Literal["user_left"] = "user_left"
    user: WsUserInfo


# --- Клиент -> сервер ---
class PingMessage(BaseSchema):
    type: Literal["ping"] = "ping"


ClientMessage = Annotated[
    PingMessage
    | PlacePixelMessage
    | KickPlayerMessage
    | SelectTeamMessage
    | StartMatchMessage
    | MovePawnMessage
    | PlaceWallMessage
    | SurrenderMatchMessage
    | CancelStartMessage,
    Field(discriminator="type"),
]

client_message_adapter = TypeAdapter(ClientMessage)
