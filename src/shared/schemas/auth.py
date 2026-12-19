from datetime import datetime

from pydantic import EmailStr, Field

from shared.schemas.base import BaseSchema
from shared.schemas.user import UserResponse


class EmailRequest(BaseSchema):
    email: EmailStr


class ConfirmEmailRequest(EmailRequest):
    code: str = Field(pattern=r"^[0-9]{6}$")
    password: str = Field(min_length=8, max_length=32)


class LoginRequest(BaseSchema):
    email: EmailStr
    password: str


class UpdateNicknameRequest(BaseSchema):
    nickname: str = Field(min_length=3, max_length=24)


class AuthResponse(BaseSchema):
    session_token: str
    user: UserResponse


class SessionInfoResponse(BaseSchema):
    user_id: int
    nickname: str
    clan_id: int | None
    created_at: datetime