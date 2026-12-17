from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from server.core import sessions
from server.exceptions.auth import InvalidAvatarError, NicknameTakenError
from server.models.user import User
from server.repositories.user_repo import UserRepository
from server.settings import settings

ALLOWED_CONTENT_TYPES: set[str] = {"image/png", "image/jpeg", "image/jpg"}


def _detect_image_ext(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    return None


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._users = UserRepository(session)

    async def update_nickname(self, user: User, token: str, raw_nickname: str) -> User:
        nickname = raw_nickname.strip()
        if not nickname:
            raise ValueError("Никнейм не может быть пустым")
        existing = await self._users.get_by_nickname(nickname)
        if existing is not None and existing.id != user.id:
            raise NicknameTakenError

        user.nickname = nickname
        await self._session.flush()
        await self._session.refresh(user)
        await sessions.update_session_nickname(token, nickname)
        return user

    async def update_avatar(self, user: User, file: UploadFile) -> User:
        if file.content_type not in ALLOWED_CONTENT_TYPES:
            raise InvalidAvatarError(reason="Допустимы только изображения PNG или JPG")

        raw = await file.read(settings.max_avatar_bytes + 1)
        if len(raw) > settings.max_avatar_bytes:
            raise InvalidAvatarError(reason=f"Размер файла не должен превышать {settings.MAX_AVATAR_SIZE_MB} МБ")

        ext = _detect_image_ext(raw)
        if ext is None:
            raise InvalidAvatarError(reason="Файл поврежден")

        avatars_dir = settings.uploads_path / "avatars"
        avatars_dir.mkdir(parents=True, exist_ok=True)

        if user.avatar_url and user.avatar_url.startswith("/uploads/avatars/"):
            old_path = avatars_dir / Path(user.avatar_url).name
            old_path.unlink(missing_ok=True)

        filename = f"{user.id}_{uuid4().hex[:12]}.{ext}"
        (avatars_dir / filename).write_bytes(raw)

        user.avatar_url = f"/uploads/avatars/{filename}"
        await self._session.flush()
        await self._session.refresh(user)
        return user
