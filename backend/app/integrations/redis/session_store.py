import json
import time
from collections.abc import Awaitable
from dataclasses import dataclass
from typing import Any, cast
from uuid import UUID

from app.core.config import get_settings
from app.core.security import generate_session_token, hash_session_token
from app.integrations.redis.client import redis_client

settings = get_settings()
REFRESH_AFTER_SECONDS = 300


@dataclass(slots=True)
class SessionData:
    user_id: UUID
    created_at: int
    last_seen_at: int


def _session_key(token_hash: str) -> str:
    return f"session:{token_hash}"


def _user_sessions_key(user_id: UUID) -> str:
    return f"user_sessions:{user_id}"


async def create_session(user_id: UUID) -> str:
    token = generate_session_token()
    token_hash = hash_session_token(token)
    now = int(time.time())
    payload = {
        "userId": str(user_id),
        "createdAt": now,
        "lastSeenAt": now,
    }
    key = _session_key(token_hash)
    await redis_client.setex(
        key,
        settings.session_ttl_seconds,
        json.dumps(payload),
    )
    await cast(
        Awaitable[int],
        redis_client.sadd(_user_sessions_key(user_id), token_hash),
    )
    await cast(
        Awaitable[int],
        redis_client.expire(
            _user_sessions_key(user_id), settings.session_absolute_ttl_seconds
        ),
    )
    return token


async def get_session(token: str) -> SessionData | None:
    token_hash = hash_session_token(token)
    raw = await redis_client.get(_session_key(token_hash))
    if not raw:
        return None
    payload = json.loads(raw)
    now = int(time.time())
    created_at = int(payload["createdAt"])
    if now - created_at > settings.session_absolute_ttl_seconds:
        await delete_session(token)
        return None
    last_seen_at = int(payload["lastSeenAt"])
    if now - last_seen_at >= REFRESH_AFTER_SECONDS:
        payload["lastSeenAt"] = now
        await redis_client.setex(
            _session_key(token_hash),
            settings.session_ttl_seconds,
            json.dumps(payload),
        )
    return SessionData(
        user_id=UUID(payload["userId"]),
        created_at=created_at,
        last_seen_at=last_seen_at,
    )


async def delete_session(token: str) -> None:
    token_hash = hash_session_token(token)
    raw = await redis_client.get(_session_key(token_hash))
    if raw:
        try:
            user_id = UUID(json.loads(raw)["userId"])
            await cast(
                Awaitable[int],
                redis_client.srem(_user_sessions_key(user_id), token_hash),
            )
        except (KeyError, ValueError):
            pass
    await redis_client.delete(_session_key(token_hash))


async def delete_user_sessions(user_id: UUID) -> None:
    key = _user_sessions_key(user_id)
    token_hashes = await cast(Awaitable[set[Any]], redis_client.smembers(key))
    if token_hashes:
        await redis_client.delete(
            *[_session_key(token_hash) for token_hash in token_hashes]
        )
    await redis_client.delete(key)
