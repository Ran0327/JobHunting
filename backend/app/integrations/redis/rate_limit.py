from app.integrations.redis.client import redis_client


async def hit(key: str, limit: int, window_seconds: int) -> bool:
    count = await redis_client.incr(key)
    if count == 1:
        await redis_client.expire(key, window_seconds)
    return count <= limit


async def reset(key: str) -> None:
    await redis_client.delete(key)
