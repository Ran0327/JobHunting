from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.ai import AiMessage, AiMessageAttachment, AiThread
from app.domain.entities.ai import (
    AiAttachmentEntity,
    AiMessageEntity,
    AiThreadEntity,
)


class AiThreadRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, thread: AiThreadEntity) -> AiThreadEntity:
        row = AiThread(
            id=thread.id,
            user_id=thread.user_id,
            title=thread.title,
            last_message_at=thread.last_message_at,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def list_by_user(self, user_id: UUID) -> list[AiThreadEntity]:
        rows = await self.session.scalars(
            select(AiThread)
            .where(AiThread.user_id == user_id, AiThread.deleted_at.is_(None))
            .order_by(AiThread.last_message_at.desc(), AiThread.updated_at.desc())
        )
        return [self._to_entity(row) for row in rows]

    async def get_owned(self, thread_id: UUID, user_id: UUID) -> AiThreadEntity | None:
        row = await self.session.get(AiThread, thread_id)
        if not row or row.user_id != user_id or row.deleted_at is not None:
            return None
        return self._to_entity(row)

    async def update(
        self, thread_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> AiThreadEntity | None:
        row = await self.session.get(AiThread, thread_id)
        if not row or row.user_id != user_id or row.deleted_at is not None:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    async def soft_delete(self, thread_id: UUID, user_id: UUID) -> bool:
        row = await self.session.get(AiThread, thread_id)
        if not row or row.user_id != user_id or row.deleted_at is not None:
            return False
        row.deleted_at = datetime.now(UTC)
        await self.session.flush()
        return True

    @staticmethod
    def _to_entity(row: AiThread) -> AiThreadEntity:
        return AiThreadEntity(
            id=row.id,
            user_id=row.user_id,
            title=row.title,
            last_message_at=row.last_message_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class AiMessageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, message: AiMessageEntity) -> AiMessageEntity:
        row = AiMessage(
            id=message.id,
            thread_id=message.thread_id,
            client_message_id=message.client_message_id,
            role=message.role,
            content=message.content,
            status=message.status,
            model=message.model,
            prompt_tokens=message.prompt_tokens,
            completion_tokens=message.completion_tokens,
            error_code=message.error_code,
            completed_at=message.completed_at,
        )
        self.session.add(row)
        await self.session.flush()
        for attachment in message.attachments:
            self.session.add(
                AiMessageAttachment(
                    id=attachment.id,
                    message_id=message.id,
                    file_id=attachment.file_id,
                    kind=attachment.kind,
                    position=attachment.position,
                )
            )
        await self.session.flush()
        return self._to_entity(row)

    async def get_by_client_id(
        self, thread_id: UUID, client_message_id: str
    ) -> AiMessageEntity | None:
        row = await self.session.scalar(
            select(AiMessage).where(
                AiMessage.thread_id == thread_id,
                AiMessage.client_message_id == client_message_id,
            )
        )
        return self._to_entity(row) if row else None

    async def get(self, message_id: UUID) -> AiMessageEntity | None:
        row = await self.session.get(AiMessage, message_id)
        if not row:
            return None
        entity = self._to_entity(row)
        attachments = await self._attachments_for([message_id])
        entity.attachments = attachments.get(message_id, [])
        return entity

    async def list_by_thread(
        self, thread_id: UUID, *, limit: int = 100
    ) -> list[AiMessageEntity]:
        rows = list(
            await self.session.scalars(
                select(AiMessage)
                .where(AiMessage.thread_id == thread_id)
                .order_by(AiMessage.seq)
                .limit(limit)
            )
        )
        attachments = await self._attachments_for([row.id for row in rows])
        result = []
        for row in rows:
            entity = self._to_entity(row)
            entity.attachments = attachments.get(row.id, [])
            result.append(entity)
        return result

    async def list_context(
        self, thread_id: UUID, *, limit: int = 20
    ) -> list[AiMessageEntity]:
        rows = list(
            await self.session.scalars(
                select(AiMessage)
                .where(
                    AiMessage.thread_id == thread_id,
                    AiMessage.status == "complete",
                )
                .order_by(AiMessage.seq.desc())
                .limit(limit)
            )
        )
        rows.reverse()
        return [self._to_entity(row) for row in rows]

    async def update(
        self, message_id: UUID, values: dict[str, object]
    ) -> AiMessageEntity | None:
        row = await self.session.get(AiMessage, message_id)
        if not row:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    async def count_by_thread(self, thread_id: UUID) -> int:
        rows = await self.session.scalars(
            select(AiMessage.id).where(AiMessage.thread_id == thread_id)
        )
        return len(list(rows))

    async def _attachments_for(
        self, message_ids: list[UUID]
    ) -> dict[UUID, list[AiAttachmentEntity]]:
        if not message_ids:
            return {}
        rows = await self.session.scalars(
            select(AiMessageAttachment)
            .where(AiMessageAttachment.message_id.in_(message_ids))
            .order_by(AiMessageAttachment.message_id, AiMessageAttachment.position)
        )
        result: dict[UUID, list[AiAttachmentEntity]] = {}
        for row in rows:
            result.setdefault(row.message_id, []).append(
                AiAttachmentEntity(
                    id=row.id,
                    file_id=row.file_id,
                    kind=row.kind,
                    position=row.position,
                )
            )
        return result

    @staticmethod
    def _to_entity(row: AiMessage) -> AiMessageEntity:
        return AiMessageEntity(
            id=row.id,
            thread_id=row.thread_id,
            client_message_id=row.client_message_id,
            role=row.role,
            content=row.content,
            status=row.status,
            model=row.model,
            prompt_tokens=row.prompt_tokens,
            completion_tokens=row.completion_tokens,
            error_code=row.error_code,
            seq=row.seq,
            created_at=row.created_at,
            completed_at=row.completed_at,
        )
