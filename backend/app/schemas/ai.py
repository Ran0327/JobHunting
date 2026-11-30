import datetime as dt
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities.ai import (
    AiAttachmentEntity,
    AiMessageEntity,
    AiThreadEntity,
)


class ThreadOut(BaseModel):
    id: UUID
    title: str
    lastMessageAt: dt.datetime | None
    createdAt: dt.datetime | None
    updatedAt: dt.datetime | None

    @classmethod
    def from_entity(cls, entity: AiThreadEntity) -> "ThreadOut":
        return cls(
            id=entity.id,
            title=entity.title,
            lastMessageAt=entity.last_message_at,
            createdAt=entity.created_at,
            updatedAt=entity.updated_at,
        )


class AttachmentOut(BaseModel):
    fileId: UUID
    kind: str

    @classmethod
    def from_entity(cls, entity: AiAttachmentEntity) -> "AttachmentOut":
        return cls(fileId=entity.file_id, kind=entity.kind)


class MessageOut(BaseModel):
    id: UUID
    role: str
    content: str
    status: str
    createdAt: dt.datetime | None
    completedAt: dt.datetime | None
    attachments: list[AttachmentOut]

    @classmethod
    def from_entity(cls, entity: AiMessageEntity) -> "MessageOut":
        return cls(
            id=entity.id,
            role=entity.role,
            content=entity.content,
            status=entity.status,
            createdAt=entity.created_at,
            completedAt=entity.completed_at,
            attachments=[AttachmentOut.from_entity(item) for item in entity.attachments],
        )


class ThreadCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=120)


class StreamRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=8000)
    fileIds: list[UUID] = Field(default_factory=list, max_length=5)
    clientMessageId: str | None = Field(default=None, max_length=64)
