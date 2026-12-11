from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from server.api.deps import get_bearer_token, get_current_user
from server.core.postgres import get_session
from server.models.user import User
from server.services.user_service import UserService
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
    updated = await UserService(db_session).update_nickname(user, token, payload.nickname)
    return UserResponse.model_validate(updated)


@router.post("/me/avatar", response_model=UserResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_session),
) -> UserResponse:
    updated = await UserService(db_session).update_avatar(user, file)
    return UserResponse.model_validate(updated)