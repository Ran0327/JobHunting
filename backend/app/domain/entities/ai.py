from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class AiAttachmentEntity:
    id: UUID
    file_id: UUID
    kind: str
    position: int


@dataclass(slots=True)
class AiMessageEntity:
    id: UUID
    thread_id: UUID
    client_message_id: str | None
    role: str
    content: str
    status: str
    model: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    error_code: str | None
    seq: int | None = None
    created_at: datetime | None = None
    completed_at: datetime | None = None
    attachments: list[AiAttachmentEntity] = field(default_factory=list)


@dataclass(slots=True)
class AiThreadEntity:
    id: UUID
    user_id: UUID
    title: str
    last_message_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
