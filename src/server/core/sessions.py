import json
from datetime import UTC, datetime

from server.core.redis import get_redis
from server.core.security import generate_session_token, hash_session_token
from server.settings import settings

SESSION_KEY_PREFIX = "session:"


def _key(token_hash: str) -> str:
    return f"{SESSION_KEY_PREFIX}{token_hash}"


async def create_session(user_id: int, nickname: str, clan_id: int | None = None) -> str:
    token = generate_session_token()
    payload = {
        "version": await get_redis().get(f"session-version:{user_id}"),
        "user_id": user_id,
        "nickname": nickname,
        "clan_id": clan_id,
        "created_at": datetime.now(UTC).isoformat(),
    }
    ttl_seconds = settings.SESSION_TTL_DAYS * 24 * 60 * 60
    await get_redis().set(_key(hash_session_token(token)), json.dumps(payload), ex=ttl_seconds)
    return token


async def get_session(token: str) -> dict | None:
    raw = await get_redis().get(_key(hash_session_token(token)))
    if raw is None:
        return None
    payload = json.loads(raw)
    if payload.get("version") != await get_redis().get(f"session-version:{payload['user_id']}"):
        return None
    payload.pop("version", None)
    return payload


async def revoke_all(user_id: int) -> None:
    await get_redis().incr(f"session-version:{user_id}")


async def delete_session(token: str) -> None:
    await get_redis().delete(_key(hash_session_token(token)))


async def update_session_nickname(token: str, nickname: str) -> None:
    redis = get_redis()
    key = _key(hash_session_token(token))
    raw = await redis.get(key)
    if raw is None:
        return
    payload = json.loads(raw)
    payload["nickname"] = nickname
    ttl = await redis.ttl(key)
    await redis.set(key, json.dumps(payload), ex=ttl if ttl > 0 else None)

async def update_session_clan(token: str, clan_id: int | None) -> None:
    redis = get_redis()
    key = _key(hash_session_token(token))
    raw = await redis.get(key)
    if raw is None:
        return
    payload = json.loads(raw)
    payload["clan_id"] = clan_id
    ttl = await redis.ttl(key)
    await redis.set(key, json.dumps(payload), ex=ttl if ttl > 0 else None)
