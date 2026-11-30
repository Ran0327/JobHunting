import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities.resume import (
    ResumeDraftEntity,
    ResumeEntity,
    ResumeSectionEntity,
    ResumeTaskEntity,
)


class SectionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(max_length=80)
    beforeText: str = ""
    afterText: str = ""


class SectionOut(BaseModel):
    title: str
    beforeText: str
    afterText: str

    @classmethod
    def from_entity(cls, entity: ResumeSectionEntity) -> "SectionOut":
        return cls(
            title=entity.title,
            beforeText=entity.before_text,
            afterText=entity.after_text,
        )


class DraftSummaryOut(BaseModel):
    id: UUID
    label: str
    summary: str
    source: str
    createdAt: datetime | None
    updatedAt: datetime | None
    wordCount: int

    @classmethod
    def from_entity(cls, entity: ResumeDraftEntity) -> "DraftSummaryOut":
        return cls(
            id=entity.id,
            label=entity.label,
            summary=entity.summary,
            source=entity.source,
            createdAt=entity.created_at,
            updatedAt=entity.updated_at,
            wordCount=_word_count(entity.body_text),
        )


class DraftOut(DraftSummaryOut):
    bodyText: str | None
    documentFileId: UUID | None
    documentUpdatedAt: datetime | None
    sections: list[SectionOut]

    @classmethod
    def from_entity(cls, entity: ResumeDraftEntity) -> "DraftOut":
        return cls(
            id=entity.id,
            label=entity.label,
            summary=entity.summary,
            source=entity.source,
            createdAt=entity.created_at,
            updatedAt=entity.updated_at,
            wordCount=_word_count(entity.body_text),
            bodyText=entity.body_text,
            documentFileId=entity.document_file_id,
            documentUpdatedAt=entity.document_updated_at,
            sections=[SectionOut.from_entity(section) for section in entity.sections],
        )


class TaskOut(BaseModel):
    taskKey: str
    title: str
    detail: str
    done: bool

    @classmethod
    def from_entity(cls, entity: ResumeTaskEntity) -> "TaskOut":
        return cls(
            taskKey=entity.task_key,
            title=entity.title,
            detail=entity.detail,
            done=entity.done,
        )


class ResumeOut(BaseModel):
    id: UUID
    name: str
    target: str
    blurb: str
    summary: str
    status: str
    createdAt: datetime | None
    updatedAt: datetime | None
    drafts: list[DraftSummaryOut]
    tasks: list[TaskOut]

    @classmethod
    def from_entity(cls, entity: ResumeEntity) -> "ResumeOut":
        return cls(
            id=entity.id,
            name=entity.name,
            target=entity.target,
            blurb=entity.blurb,
            summary=entity.summary,
            status=entity.status,
            createdAt=entity.created_at,
            updatedAt=entity.updated_at,
            drafts=[DraftSummaryOut.from_entity(draft) for draft in entity.drafts],
            tasks=[TaskOut.from_entity(task) for task in entity.tasks],
        )


class ResumeDetailOut(BaseModel):
    id: UUID
    name: str
    target: str
    blurb: str
    summary: str
    status: str
    createdAt: datetime | None
    updatedAt: datetime | None
    drafts: list[DraftOut]
    tasks: list[TaskOut]

    @classmethod
    def from_entity(cls, entity: ResumeEntity) -> "ResumeDetailOut":
        return cls(
            id=entity.id,
            name=entity.name,
            target=entity.target,
            blurb=entity.blurb,
            summary=entity.summary,
            status=entity.status,
            createdAt=entity.created_at,
            updatedAt=entity.updated_at,
            drafts=[DraftOut.from_entity(draft) for draft in entity.drafts],
            tasks=[TaskOut.from_entity(task) for task in entity.tasks],
        )


class ResumeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    target: str | None = Field(default=None, max_length=120)


class ResumeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    target: str | None = Field(default=None, max_length=120)
    blurb: str | None = None
    summary: str | None = None


class DraftCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(default="新记录", max_length=80)
    fromDraftId: UUID | None = None
    documentFileId: UUID | None = None
    bodyText: str | None = None
    summary: str | None = None
    sections: list[SectionIn] | None = None


class DraftUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str | None = Field(default=None, max_length=80)
    summary: str | None = None
    bodyText: str | None = None
    documentFileId: UUID | None = None
    sections: list[SectionIn] | None = None


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    done: bool | None = None
    title: str | None = Field(default=None, max_length=200)
    detail: str | None = None


def _word_count(text: str | None) -> int:
    if not text:
        return 0
    return len(re.sub(r"\s+", "", text))
