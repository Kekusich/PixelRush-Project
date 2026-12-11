from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from server.api.deps import get_bearer_token, get_current_user
from server.core import sessions
from server.core.postgres import get_session
from server.exceptions.auth import NicknameTakenError
from server.models.user import User
from server.repositories.user_repo import UserRepository
from shared.schemas.auth import UpdateNicknameRequest
from shared.schemas.user import UserResponse

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: UpdateNicknameRequest,
    user: User = Depends(get_current_user),
    token: str = Depends(get_bearer_token),
    db_session: AsyncSession = Depends(get_session),
) -> UserResponse:
    nickname = payload.nickname.strip()
    repo = UserRepository(db_session)
    existing = await repo.get_by_nickname(nickname)
    if existing is not None and existing.id != user.id:
        raise NicknameTakenError
    user.nickname = nickname
    await db_session.flush()
    await db_session.refresh(user)
    await sessions.update_session_nickname(token, nickname)
    return UserResponse.model_validate(user)