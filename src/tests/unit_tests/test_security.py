import pytest

from unittest.mock import AsyncMock, MagicMock, patch

from server.core.security import (
    hash_password,
    verify_password,
    generate_session_token,
    hash_session_token,
)

from server.core import sessions


# Пароль должен сохраняться в виде хэша
def test_password_is_not_stored_as_plain_text():
    password = "StrongPassword123"

    hashed = hash_password(password)

    assert hashed != password


# Правильный пароль должен проходить проверку
def test_correct_password_is_verified():
    password = "StrongPassword123"
    hashed = hash_password(password)

    assert verify_password(password, hashed)


# Неправильный пароль должен отклоняться
def test_wrong_password_is_rejected():
    hashed = hash_password("CorrectPassword123")

    assert not verify_password(
        "WrongPassword123", hashed
    )


# Два созданных токена сессии должны различаться
def test_session_tokens_are_unique():
    token1 = generate_session_token()
    token2 = generate_session_token()

    assert token1 != token2


# В Redis должен сохраняться хэш токена,
# а не исходный идентификатор сессии
@pytest.mark.asyncio
async def test_session_token_is_hashed_before_storage():
    redis = AsyncMock()

    with patch(
        "server.core.sessions.get_redis",
        return_value=redis
    ):
        with patch(
            "server.core.sessions.generate_session_token",
            return_value="secret_token"
        ):
            token = await sessions.create_session(
                1, "Player1"
            )

    assert token == "secret_token"

    args = redis.set.await_args
    stored_key = args.args[0]

    assert stored_key == (
        sessions.SESSION_KEY_PREFIX
        + hash_session_token("secret_token")
    )

    assert "secret_token" not in stored_key


# После удаления сессии Redis должен удалить ее запись
@pytest.mark.asyncio
async def test_delete_session_removes_redis_record():
    redis = AsyncMock()

    with patch(
        "server.core.sessions.get_redis",
        return_value=redis
    ):
        await sessions.delete_session("secret_token")

    redis.delete.assert_awaited_once_with(
        sessions._key(
            hash_session_token("secret_token")
        )
    )
