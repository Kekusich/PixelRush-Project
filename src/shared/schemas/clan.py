from datetime import datetime

from pydantic import Field

from shared.schemas.base import BaseSchema


class ClanMemberResponse(BaseSchema):
    user_id: int
    nickname: str
    level: int
    is_owner: bool = False


class ClanResponse(BaseSchema):
    id: int
    name: str
    description: str
    owner_id: int
    owner_nickname: str
    max_members: int
    current_members: int
    members: list[ClanMemberResponse]
    created_at: datetime


class ClanListItem(BaseSchema):
    id: int
    name: str
    description: str
    current_members: int
    max_members: int


class CreateClanRequest(BaseSchema):
    name: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=1, max_length=512)


class UpdateClanRequest(BaseSchema):
    name: str | None = Field(default=None, min_length=1, max_length=40)
    description: str | None = Field(default=None, min_length=1, max_length=512)


class TransferOwnershipRequest(BaseSchema):
    nickname: str = Field(min_length=3, max_length=64)
