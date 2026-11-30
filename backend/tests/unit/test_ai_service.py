from collections.abc import AsyncIterator
from datetime import datetime
from uuid import UUID, uuid4

import pytest

from app.core.errors import ConflictError, NotFoundError
from app.domain.entities.ai import AiMessageEntity, AiThreadEntity
from app.integrations.llm.base import ChatMessage
from app.services import ai_service
from app.services.ai_service import AiChatServiceD


class FakeThreadRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, AiThreadEntity] = {}
        self.updated: list[dict[str, object]] = []

    async def get_owned(self, thread_id, user_id):
        item = self.items.get(thread_id)
        return item if item and item.user_id == user_id else None

    async def update(self, thread_id, user_id, values):
        item = self.items.get(thread_id)
        if not item:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        self.updated.append(values)
        return item


class FakeMessageRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, AiMessageEntity] = {}
        self.context: list[AiMessageEntity] = []

    async def create(self, message):
        self.items[message.id] = message
        return message

    async def get_by_client_id(self, thread_id, client_message_id):
        return next(
            (
                item
                for item in self.items.values()
                if item.thread_id == thread_id
                and item.client_message_id == client_message_id
            ),
            None,
        )

    async def list_context(self, thread_id, *, limit=20):
        return self.context[-limit:]

    async def update(self, message_id, values):
        item = self.items.get(message_id)
        if not item:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.ai_threads = FakeThreadRepository()
        self.ai_messages = FakeMessageRepository()
        self.commits = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return None

    async def commit(self) -> None:
        self.commits += 1


class FakeLLM:
    def stream(
        self, messages: list[ChatMessage], session_id: str | None = None
    ) -> AsyncIterator[str]:
        async def generator():
            yield "你"
            yield "好"

        return generator()


@pytest.fixture(autouse=True)
def allow_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_hit(*args, **kwargs) -> bool:
        return True

    monkeypatch.setattr(ai_service.rate_limit, "hit", fake_hit)


def make_thread(user_id: UUID) -> AiThreadEntity:
    return AiThreadEntity(
        id=uuid4(),
        user_id=user_id,
        title="新对话",
        last_message_at=None,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )


@pytest.mark.asyncio
async def test_prepare_creates_messages_and_updates_title() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    thread = make_thread(user_id)
    uow.ai_threads.items[thread.id] = thread
    service = AiChatServiceD(uow_factory=lambda: uow, llm=FakeLLM())

    context = await service.prepare(
        user_id=user_id,
        thread_id=thread.id,
        content="帮我看看这份简历",
        file_ids=[],
        client_message_id="client-1",
    )

    assert context.thread_id == thread.id
    assert thread.title == "帮我看看这份简历"
    assert len(uow.ai_messages.items) == 2
    assert uow.commits == 1


@pytest.mark.asyncio
async def test_stream_emits_meta_delta_done_and_finalizes() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    thread = make_thread(user_id)
    uow.ai_threads.items[thread.id] = thread
    service = AiChatServiceD(uow_factory=lambda: uow, llm=FakeLLM())
    context = await service.prepare(
        user_id=user_id,
        thread_id=thread.id,
        content="你好",
        file_ids=[],
        client_message_id=None,
    )

    events = [chunk async for chunk in service.stream(context)]

    assert any("event: meta" in event for event in events)
    assert any("event: delta" in event for event in events)
    assert any("event: done" in event for event in events)
    assistant = next(
        item for item in uow.ai_messages.items.values() if item.role == "assistant"
    )
    assert assistant.content == "你好"
    assert assistant.status == "complete"


@pytest.mark.asyncio
async def test_prepare_rejects_missing_thread() -> None:
    uow = FakeUnitOfWork()
    service = AiChatServiceD(uow_factory=lambda: uow, llm=FakeLLM())

    with pytest.raises(NotFoundError):
        await service.prepare(
            user_id=uuid4(),
            thread_id=uuid4(),
            content="你好",
            file_ids=[],
            client_message_id=None,
        )


@pytest.mark.asyncio
async def test_prepare_rejects_duplicate_client_message() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    thread = make_thread(user_id)
    uow.ai_threads.items[thread.id] = thread
    service = AiChatServiceD(uow_factory=lambda: uow, llm=FakeLLM())
    await service.prepare(
        user_id=user_id,
        thread_id=thread.id,
        content="你好",
        file_ids=[],
        client_message_id="same",
    )

    with pytest.raises(ConflictError):
        await service.prepare(
            user_id=user_id,
            thread_id=thread.id,
            content="再来一次",
            file_ids=[],
            client_message_id="same",
        )
