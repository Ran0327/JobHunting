from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.resume import (
    Resume,
    ResumeDraft,
    ResumeDraftSection,
    ResumeTask,
)
from app.domain.entities.resume import (
    ResumeDraftEntity,
    ResumeEntity,
    ResumeSectionEntity,
    ResumeTaskEntity,
)


class ResumeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_by_user(
        self, user_id: UUID, include_archived: bool = False
    ) -> list[ResumeEntity]:
        statement = select(Resume).where(Resume.user_id == user_id)
        if not include_archived:
            statement = statement.where(Resume.status == "active")
        rows = await self.session.scalars(statement.order_by(Resume.updated_at.desc()))
        return [self._to_entity(row) for row in rows]

    async def get_owned(self, resume_id: UUID, user_id: UUID) -> ResumeEntity | None:
        row = await self.session.get(Resume, resume_id)
        if not row or row.user_id != user_id:
            return None
        return self._to_entity(row)

    async def create(self, resume: ResumeEntity) -> ResumeEntity:
        row = Resume(
            id=resume.id,
            user_id=resume.user_id,
            name=resume.name,
            target=resume.target,
            blurb=resume.blurb,
            summary=resume.summary,
            status=resume.status,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def update(
        self, resume_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> ResumeEntity | None:
        row = await self.session.get(Resume, resume_id)
        if not row or row.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    async def archive(self, resume_id: UUID, user_id: UUID) -> bool:
        row = await self.session.get(Resume, resume_id)
        if not row or row.user_id != user_id:
            return False
        row.status = "archived"
        await self.session.flush()
        return True

    async def list_tasks(self, resume_id: UUID) -> list[ResumeTaskEntity]:
        rows = await self.session.scalars(
            select(ResumeTask)
            .where(ResumeTask.resume_id == resume_id)
            .order_by(ResumeTask.position, ResumeTask.task_key)
        )
        return [self._task_to_entity(row) for row in rows]

    async def create_task(self, task: ResumeTaskEntity) -> ResumeTaskEntity:
        row = ResumeTask(
            id=task.id,
            resume_id=task.resume_id,
            task_key=task.task_key,
            title=task.title,
            detail=task.detail,
            done=task.done,
            position=task.position,
        )
        self.session.add(row)
        await self.session.flush()
        return self._task_to_entity(row)

    async def get_task(self, resume_id: UUID, task_key: str) -> ResumeTaskEntity | None:
        row = await self.session.scalar(
            select(ResumeTask).where(
                ResumeTask.resume_id == resume_id,
                ResumeTask.task_key == task_key,
            )
        )
        return self._task_to_entity(row) if row else None

    async def update_task(
        self, resume_id: UUID, task_key: str, values: dict[str, object]
    ) -> ResumeTaskEntity | None:
        row = await self.session.scalar(
            select(ResumeTask).where(
                ResumeTask.resume_id == resume_id,
                ResumeTask.task_key == task_key,
            )
        )
        if not row:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        return self._task_to_entity(row)

    @staticmethod
    def _to_entity(row: Resume) -> ResumeEntity:
        return ResumeEntity(
            id=row.id,
            user_id=row.user_id,
            name=row.name,
            target=row.target,
            blurb=row.blurb,
            summary=row.summary,
            status=row.status,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _task_to_entity(row: ResumeTask) -> ResumeTaskEntity:
        return ResumeTaskEntity(
            id=row.id,
            resume_id=row.resume_id,
            task_key=row.task_key,
            title=row.title,
            detail=row.detail,
            done=row.done,
            position=row.position,
        )


class DraftRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_by_resume(
        self, resume_id: UUID, include_sections: bool = False
    ) -> list[ResumeDraftEntity]:
        rows = list(
            await self.session.scalars(
                select(ResumeDraft)
                .where(ResumeDraft.resume_id == resume_id)
                .order_by(ResumeDraft.created_at)
            )
        )
        sections = (
            await self._sections_for([row.id for row in rows]) if include_sections else {}
        )
        return [
            self._to_entity(row, sections.get(row.id, [])) for row in rows
        ]

    async def list_by_resume_ids(
        self, resume_ids: list[UUID]
    ) -> dict[UUID, list[ResumeDraftEntity]]:
        if not resume_ids:
            return {}
        rows = await self.session.scalars(
            select(ResumeDraft)
            .where(ResumeDraft.resume_id.in_(resume_ids))
            .order_by(ResumeDraft.created_at)
        )
        result: dict[UUID, list[ResumeDraftEntity]] = {}
        for row in rows:
            result.setdefault(row.resume_id, []).append(self._to_entity(row, []))
        return result

    async def get_owned(
        self, draft_id: UUID, user_id: UUID
    ) -> ResumeDraftEntity | None:
        row = await self.session.scalar(
            select(ResumeDraft)
            .join(Resume, Resume.id == ResumeDraft.resume_id)
            .where(ResumeDraft.id == draft_id, Resume.user_id == user_id)
        )
        if not row:
            return None
        sections = await self.sections(row.id)
        return self._to_entity(row, sections)

    async def sections(self, draft_id: UUID) -> list[ResumeSectionEntity]:
        rows = await self.session.scalars(
            select(ResumeDraftSection)
            .where(ResumeDraftSection.draft_id == draft_id)
            .order_by(ResumeDraftSection.position)
        )
        return [self._section_to_entity(row) for row in rows]

    async def count_by_resume(self, resume_id: UUID) -> int:
        rows = await self.session.scalars(
            select(ResumeDraft.id).where(ResumeDraft.resume_id == resume_id)
        )
        return len(list(rows))

    async def create(self, draft: ResumeDraftEntity) -> ResumeDraftEntity:
        row = ResumeDraft(
            id=draft.id,
            resume_id=draft.resume_id,
            label=draft.label,
            summary=draft.summary,
            body_text=draft.body_text,
            document_file_id=draft.document_file_id,
            document_updated_at=draft.document_updated_at,
            source=draft.source,
        )
        self.session.add(row)
        await self.session.flush()
        await self.replace_sections(draft.id, draft.sections)
        return self._to_entity(row, draft.sections)

    async def update(
        self, draft_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> ResumeDraftEntity | None:
        row = await self.session.scalar(
            select(ResumeDraft)
            .join(Resume, Resume.id == ResumeDraft.resume_id)
            .where(ResumeDraft.id == draft_id, Resume.user_id == user_id)
        )
        if not row:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        sections = await self.sections(draft_id)
        return self._to_entity(row, sections)

    async def replace_sections(
        self, draft_id: UUID, sections: list[ResumeSectionEntity]
    ) -> None:
        await self.session.execute(
            delete(ResumeDraftSection).where(
                ResumeDraftSection.draft_id == draft_id
            )
        )
        for position, section in enumerate(sections):
            self.session.add(
                ResumeDraftSection(
                    draft_id=draft_id,
                    position=position,
                    title=section.title,
                    before_text=section.before_text,
                    after_text=section.after_text,
                )
            )
        await self.session.flush()

    async def delete(self, draft_id: UUID, user_id: UUID) -> bool:
        row = await self.session.scalar(
            select(ResumeDraft)
            .join(Resume, Resume.id == ResumeDraft.resume_id)
            .where(ResumeDraft.id == draft_id, Resume.user_id == user_id)
        )
        if not row:
            return False
        await self.session.delete(row)
        await self.session.flush()
        return True

    async def _sections_for(
        self, draft_ids: list[UUID]
    ) -> dict[UUID, list[ResumeSectionEntity]]:
        if not draft_ids:
            return {}
        rows = await self.session.scalars(
            select(ResumeDraftSection)
            .where(ResumeDraftSection.draft_id.in_(draft_ids))
            .order_by(ResumeDraftSection.draft_id, ResumeDraftSection.position)
        )
        result: dict[UUID, list[ResumeSectionEntity]] = {}
        for row in rows:
            result.setdefault(row.draft_id, []).append(self._section_to_entity(row))
        return result

    @staticmethod
    def _to_entity(
        row: ResumeDraft, sections: list[ResumeSectionEntity]
    ) -> ResumeDraftEntity:
        return ResumeDraftEntity(
            id=row.id,
            resume_id=row.resume_id,
            label=row.label,
            summary=row.summary,
            body_text=row.body_text,
            document_file_id=row.document_file_id,
            source=row.source,
            created_at=row.created_at,
            updated_at=row.updated_at,
            document_updated_at=row.document_updated_at,
            sections=sections,
        )

    @staticmethod
    def _section_to_entity(row: ResumeDraftSection) -> ResumeSectionEntity:
        return ResumeSectionEntity(
            title=row.title,
            before_text=row.before_text,
            after_text=row.after_text,
            position=row.position,
        )
