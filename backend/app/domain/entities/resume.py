from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class ResumeSectionEntity:
    title: str
    before_text: str
    after_text: str
    position: int = 0


@dataclass(slots=True)
class ResumeDraftEntity:
    id: UUID
    resume_id: UUID
    label: str
    summary: str
    body_text: str | None
    document_file_id: UUID | None
    source: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    document_updated_at: datetime | None = None
    sections: list[ResumeSectionEntity] = field(default_factory=list)


@dataclass(slots=True)
class ResumeTaskEntity:
    id: UUID
    resume_id: UUID
    task_key: str
    title: str
    detail: str
    done: bool
    position: int


@dataclass(slots=True)
class ResumeEntity:
    id: UUID
    user_id: UUID
    name: str
    target: str
    blurb: str
    summary: str
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    drafts: list[ResumeDraftEntity] = field(default_factory=list)
    tasks: list[ResumeTaskEntity] = field(default_factory=list)
