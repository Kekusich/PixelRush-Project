from typing import Literal

from pydantic import Field

from shared.board import BOARD_HEIGHT, BOARD_WIDTH
from shared.schemas.base import BaseSchema


class CooldownMessage(BaseSchema):
    type: Literal["cooldown"] = "cooldown"
    retry_after: int
    x: int
    y: int


class PlacePixelMessage(BaseSchema):
    type: Literal["place_pixel"] = "place_pixel"
    x: int = Field(ge=0, le=BOARD_WIDTH - 1)
    y: int = Field(ge=0, le=BOARD_HEIGHT - 1)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")