from uuid import uuid4

import fakeredis.aioredis
import pytest

from app.integrations.redis import session_store


@pytest.mark.asyncio
async def test_session_roundtrip(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = fakeredis.aioredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(session_store, "redis_client", fake)
    user_id = uuid4()

    token = await session_store.create_session(user_id)
    session = await session_store.get_session(token)

    assert session is not None
    assert session.user_id == user_id

    await session_store.delete_session(token)
    assert await session_store.get_session(token) is None


@pytest.mark.asyncio
async def test_delete_all_user_sessions(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = fakeredis.aioredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(session_store, "redis_client", fake)
    user_id = uuid4()

    first = await session_store.create_session(user_id)
    second = await session_store.create_session(user_id)
    await session_store.delete_user_sessions(user_id)

    assert await session_store.get_session(first) is None
    assert await session_store.get_session(second) is None
