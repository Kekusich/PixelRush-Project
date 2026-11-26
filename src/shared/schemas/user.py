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
    created_at: datetime