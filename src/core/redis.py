from redis.asyncio import ConnectionPool, Redis

from settings import settings

pool = ConnectionPool.from_url(settings.redis_url, decode_responses=True)


def get_redis() -> Redis:
    return Redis(connection_pool=pool)