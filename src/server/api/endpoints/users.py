from uuid import uuid4

from fastapi import APIRouter, Depends, File, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from server.api.deps import get_bearer_token, get_current_user
from server.core import sessions
from server.core.postgres import get_session
from server.exceptions.auth import (
    AvatarTooLargeError,
    NicknameTakenError,
    UnsupportedAvatarTypeError,
)
from server.models.user import User
from server.repositories.user_repo import UserRepository
from server.settings import settings
from shared.schemas.auth import UpdateNicknameRequest
from shared.schemas.user import UserResponse

router = APIRouter()

AVATAR_MAX_BYTES = 2 * 1024 * 1024  # до 2 МБ, как в клиенте
_AVATAR_TYPES_BY_CONTENT_TYPE = {"image/png": ".png", "image/jpeg": ".jpg"}


def _detect_extension(content: bytes, content_type: str | None) -> str | None:
    # сначала проверяем магические байты, content_type — лишь запасной вариант
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content_type:
        return _AVATAR_TYPES_BY_CONTENT_TYPE.get(content_type.lower().split(";")[0])
    return None


def _delete_old_avatar(avatar_url: str | None) -> None:
    """Удаляет предыдущий файл аватара, если он сохранён в MEDIA_DIR."""
    if not avatar_url or "/media/" not in avatar_url:
        return
    media_dir = settings.MEDIA_DIR.resolve()
    path = (media_dir / avatar_url.rsplit("/media/", 1)[-1]).resolve()
    if path.is_relative_to(media_dir) and path.is_file():
        path.unlink()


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


@router.post("/me/avatar", response_model=UserResponse)
async def upload_avatar(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_session),
) -> UserResponse:
    content = await file.read()
    if not content or len(content) > AVATAR_MAX_BYTES:
        raise AvatarTooLargeError
    extension = _detect_extension(content, file.content_type)
    if extension is None:
        raise UnsupportedAvatarTypeError

    settings.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{extension}"
    (settings.MEDIA_DIR / filename).write_bytes(content)
    _delete_old_avatar(user.avatar_url)

    user.avatar_url = str(request.base_url).rstrip("/") + f"/media/{filename}"
    await db_session.flush()
    await db_session.refresh(user)
    return UserResponse.model_validate(user)