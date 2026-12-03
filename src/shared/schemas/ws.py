from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from shared.schemas.base import BaseSchema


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


class PixelPlacedMessage(BaseSchema):
    type: Literal["pixel_placed"] = "pixel_placed"
    x: int
    y: int
    color: str
    user: WsUserInfo


# --- Клиент -> сервер ---
class PingMessage(BaseSchema):
    type: Literal["ping"] = "ping"


class PlacePixelMessage(BaseSchema):
    type: Literal["place_pixel"] = "place_pixel"
    x: int = Field(ge=0, le=10_000)
    y: int = Field(ge=0, le=10_000)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


ClientMessage = Annotated[
    PingMessage | PlacePixelMessage,
    Field(discriminator="type"),
]

client_message_adapter = TypeAdapter(ClientMessage)
