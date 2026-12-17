import pytest

from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import UploadFile
from io import BytesIO

from server.services.user_service import (
    UserService,
    ALLOWED_CONTENT_TYPES,
)
from server.exceptions.auth import (
    InvalidAvatarError,
    NicknameTakenError,
)
from server.settings import settings


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPG_MAGIC = b"\xff\xd8\xff"


def make_user(user_id=1, nickname="Player1", avatar_url=None):
    user = MagicMock()
    user.id = user_id
    user.nickname = nickname
    user.avatar_url = avatar_url
    user.clan_id = None
    user.level = 1
    return user


def make_file(data, content_type):
    return UploadFile(
        filename="avatar",
        file=BytesIO(data),
        headers={"content-type": content_type}
    )


@pytest.fixture
def service():
    obj = UserService(AsyncMock())
    obj._users = AsyncMock()
    return obj


@pytest.fixture
def avatar_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(
        settings, "UPLOADS_DIR", str(tmp_path)
    )
    return tmp_path


# Никнейм обрезается по пробелам и сохраняется
@pytest.mark.asyncio
async def test_update_nickname_strips_and_saves(service):
    user = make_user()
    service._users.get_by_nickname.return_value = None

    with patch(
        "server.services.user_service.sessions.update_session_nickname",
        new_callable=AsyncMock
    ) as update_nick:
        result = await service.update_nickname(
            user, "token", "  NewNick  "
        )

    assert result.nickname == "NewNick"
    update_nick.assert_awaited_once_with(
        "token", "NewNick"
    )


# Нельзя использовать никнейм другого пользователя
@pytest.mark.asyncio
async def test_update_nickname_taken(service):
    user = make_user(user_id=1)
    other = make_user(user_id=2, nickname="NewNick")

    service._users.get_by_nickname.return_value = other

    with pytest.raises(NicknameTakenError):
        await service.update_nickname(
            user, "token", "NewNick"
        )

    assert user.nickname == "Player1"


# Никнейм из одних пробелов должен отклоняться
@pytest.mark.asyncio
async def test_update_nickname_rejects_blank_after_trimming(service):
    user = make_user()
    service._users.get_by_nickname.return_value = None

    with pytest.raises(ValueError):
        await service.update_nickname(
            user, "token", "   "
        )

    assert user.nickname == "Player1"


# Недопустимый формат изображения отклоняется
@pytest.mark.asyncio
async def test_avatar_invalid_content_type(service, avatar_dir):
    user = make_user()

    with pytest.raises(InvalidAvatarError):
        await service.update_avatar(
            user, make_file(PNG_MAGIC, "image/gif")
        )

    assert user.avatar_url is None