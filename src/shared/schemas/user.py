from datetime import datetime

from pydantic import EmailStr

from shared.schemas.base import BaseSchema


class UserResponse(BaseSchema):
    id: int
    email: EmailStr
    nickname: str
    avatar_url: str | None
    level: int
    pixels_placed: int
    clan_id: int | None = None
    created_at: datetime