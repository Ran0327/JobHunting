import json
import logging
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from starlette.requests import Request

from app.core.config import get_settings
from app.core.errors import AppError, ConflictError, NotFoundError, RateLimitError
from app.db.uow import UnitOfWork
from app.domain.entities.ai import AiAttachmentEntity, AiMessageEntity, AiThreadEntity
from app.integrations.llm.base import ChatMessage, LLMProvider
from app.integrations.llm.factory import get_llm
from app.integrations.redis import rate_limit
from app.services.file_service import FileServiceA

settings = get_settings()
logger = logging.getLogger(__name__)
SYSTEM_PROMPT = (
    "你是求职辅助网站的 AI 助手。回答要具体、简洁，围绕简历、岗位、投递和面试，"
    "不要编造用户没有提供的经历。"
)


@dataclass(slots=True)
class StreamContext:
    thread_id: UUID
    user_id: UUID
    user_message_id: UUID
    assistant_message_id: UUID
    messages: list[ChatMessage]


class AiThreadServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def list_threads(self, user_id: UUID) -> list[AiThreadEntity]:
        return await self.uow.ai_threads.list_by_user(user_id)

    async def create_thread(
        self, user_id: UUID, title: str | None
    ) -> AiThreadEntity:
        thread = await self.uow.ai_threads.create(
            AiThreadEntity(
                id=uuid4(),
                user_id=user_id,
                title=(title or "新对话").strip() or "新对话",
            )
        )
        await self.uow.commit()
        return thread

    async def get_thread(self, user_id: UUID, thread_id: UUID) -> AiThreadEntity:
        thread = await self.uow.ai_threads.get_owned(thread_id, user_id)
        if not thread:
            raise NotFoundError("会话不存在")
        return thread

    async def list_messages(
        self, user_id: UUID, thread_id: UUID, limit: int = 100
    ) -> list[AiMessageEntity]:
        await self.get_thread(user_id, thread_id)
        return await self.uow.ai_messages.list_by_thread(thread_id, limit=limit)

    async def delete_thread(self, user_id: UUID, thread_id: UUID) -> None:
        deleted = await self.uow.ai_threads.soft_delete(thread_id, user_id)
        if not deleted:
            raise NotFoundError("会话不存在")
        await self.uow.commit()


class AiChatServiceD:
    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork] = UnitOfWork,
        llm: LLMProvider | None = None,
    ) -> None:
        self.uow_factory = uow_factory
        self.llm = llm or get_llm()

    async def prepare(
        self,
        *,
        user_id: UUID,
        thread_id: UUID,
        content: str,
        file_ids: list[UUID],
        client_message_id: str | None,
    ) -> StreamContext:
        if not await rate_limit.hit(f"rl:ai:user:{user_id}", 30, 60):
            raise RateLimitError("AI 请求太频繁，请稍后再试")
        text = content.strip()
        if not text:
            raise AppError("消息不能为空", code="EMPTY_MESSAGE")

        async with self.uow_factory() as uow:
            thread = await uow.ai_threads.get_owned(thread_id, user_id)
            if not thread:
                raise NotFoundError("会话不存在")
            if client_message_id:
                existing = await uow.ai_messages.get_by_client_id(
                    thread_id, client_message_id
                )
                if existing:
                    raise ConflictError("这条消息已经发送过了")

            attachments: list[AiAttachmentEntity] = []
            for position, file_id in enumerate(file_ids):
                file = await FileServiceA(uow).validate_ai_attachment(
                    user_id, file_id
                )
                kind = "image" if file.purpose == "ai_image" else "document"
                attachments.append(
                    AiAttachmentEntity(
                        id=uuid4(),
                        file_id=file_id,
                        kind=kind,
                        position=position,
                    )
                )

            context = await uow.ai_messages.list_context(thread_id, limit=20)
            chat_messages = [ChatMessage(role="system", content=SYSTEM_PROMPT)]
            chat_messages.extend(
                ChatMessage(role=message.role, content=message.content)
                for message in context
            )
            chat_messages.append(ChatMessage(role="user", content=text))

            now = datetime.now(UTC)
            created_user_message = await uow.ai_messages.create(
                AiMessageEntity(
                    id=uuid4(),
                    thread_id=thread_id,
                    client_message_id=client_message_id,
                    role="user",
                    content=text,
                    status="complete",
                    model=None,
                    prompt_tokens=None,
                    completion_tokens=None,
                    error_code=None,
                    completed_at=now,
                    attachments=attachments,
                )
            )
            assistant_message = await uow.ai_messages.create(
                AiMessageEntity(
                    id=uuid4(),
                    thread_id=thread_id,
                    client_message_id=None,
                    role="assistant",
                    content="",
                    status="streaming",
                    model=settings.llm_model,
                    prompt_tokens=None,
                    completion_tokens=None,
                    error_code=None,
                )
            )

            title = thread.title
            if title == "新对话":
                title = text.replace("\n", " ")[:12] or "新对话"
            await uow.ai_threads.update(
                thread_id,
                user_id,
                {"last_message_at": now, "title": title},
            )
            await uow.commit()

        return StreamContext(
            thread_id=thread_id,
            user_id=user_id,
            user_message_id=created_user_message.id,
            assistant_message_id=assistant_message.id,
            messages=chat_messages,
        )

    async def stream(
        self, context: StreamContext, request: Request | None = None
    ) -> AsyncIterator[str]:
        yield _event(
            "meta",
            {
                "threadId": str(context.thread_id),
                "userMessageId": str(context.user_message_id),
                "assistantMessageId": str(context.assistant_message_id),
            },
        )
        chunks: list[str] = []
        aborted = False
        try:
            async for token in self.llm.stream(
                context.messages, session_id=f"ses_{context.thread_id}"
            ):
                if request is not None and await request.is_disconnected():
                    aborted = True
                    break
                chunks.append(token)
                yield _event("delta", {"text": token})
        except Exception as exc:
            code = exc.code if isinstance(exc, AppError) else "AI_UPSTREAM_ERROR"
            await self._finalize(
                context,
                content="".join(chunks),
                status="failed",
                error_code=code,
            )
            logger.exception("AI stream failed")
            yield _event(
                "error",
                {"code": code, "message": "模型服务暂时不可用，请稍后再试"},
            )
            return

        content = "".join(chunks)
        if aborted:
            await self._finalize(
                context,
                content=content,
                status="aborted",
                error_code=None,
            )
            return

        await self._finalize(
            context,
            content=content,
            status="complete",
            error_code=None,
        )
        yield _event(
            "done",
            {
                "messageId": str(context.assistant_message_id),
                "finishReason": "stop",
                "usage": None,
            },
        )

    async def _finalize(
        self,
        context: StreamContext,
        *,
        content: str,
        status: str,
        error_code: str | None,
    ) -> None:
        now = datetime.now(UTC)
        async with self.uow_factory() as uow:
            await uow.ai_messages.update(
                context.assistant_message_id,
                {
                    "content": content,
                    "status": status,
                    "error_code": error_code,
                    "completed_at": now,
                },
            )
            await uow.ai_threads.update(
                context.thread_id,
                context.user_id,
                {"last_message_at": now},
            )
            await uow.commit()


def _event(name: str, data: dict[str, object]) -> str:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
