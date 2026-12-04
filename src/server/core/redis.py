from redis.asyncio import ConnectionPool, Redis

from server.settings import settings

pool = ConnectionPool.from_url(settings.redis_url, decode_responses=True)
pool_binary = ConnectionPool.from_url(settings.redis_url, decode_responses=False)


def get_redis() -> Redis:
    return Redis(connection_pool=pool)


def get_redis_binary() -> Redis:
    return Redis(connection_pool=pool_binary)
