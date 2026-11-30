from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.errors import ConflictError, NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.resume import (
    ResumeDraftEntity,
    ResumeEntity,
    ResumeSectionEntity,
    ResumeTaskEntity,
)
from app.domain.entities.user import PreferencesEntity
from app.services.file_service import FileServiceA

DEFAULT_SECTION_TITLES = ["个人信息", "专业技能", "工作经历", "教育背景", "校园经历"]


def default_sections() -> list[ResumeSectionEntity]:
    return [
        ResumeSectionEntity(title=title, before_text="", after_text="", position=index)
        for index, title in enumerate(DEFAULT_SECTION_TITLES)
    ]


class ResumeServiceD:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def create(
        self, *, user_id: UUID, name: str, target: str | None
    ) -> ResumeEntity:
        resume = await self.uow.resumes.create(
            ResumeEntity(
                id=uuid4(),
                user_id=user_id,
                name=name,
                target=target or name,
                blurb=target or name,
                summary="",
                status="active",
            )
        )
        draft = await self.uow.drafts.create(
            ResumeDraftEntity(
                id=uuid4(),
                resume_id=resume.id,
                label="版本一",
                summary="",
                body_text="",
                document_file_id=None,
                source="editor",
                sections=default_sections(),
            )
        )
        preferences = await self.uow.preferences.get_by_user_id(user_id)
        if not preferences:
            await self.uow.preferences.create(PreferencesEntity(user_id=user_id))
        await self.uow.preferences.update(
            user_id,
            {
                "current_resume_id": resume.id,
                "current_draft_id": draft.id,
            },
        )
        await self.uow.commit()
        resume.drafts = [draft]
        return resume


class ResumeServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def list(self, user_id: UUID) -> list[ResumeEntity]:
        resumes = await self.uow.resumes.list_by_user(user_id)
        drafts = await self.uow.drafts.list_by_resume_ids([resume.id for resume in resumes])
        for resume in resumes:
            resume.drafts = drafts.get(resume.id, [])
        return resumes

    async def get(self, user_id: UUID, resume_id: UUID) -> ResumeEntity:
        resume = await self.uow.resumes.get_owned(resume_id, user_id)
        if not resume:
            raise NotFoundError("简历不存在")
        resume.drafts = await self.uow.drafts.list_by_resume(
            resume_id, include_sections=True
        )
        resume.tasks = await self.uow.resumes.list_tasks(resume_id)
        return resume

    async def update(
        self,
        user_id: UUID,
        resume_id: UUID,
        *,
        name: str | None = None,
        target: str | None = None,
        blurb: str | None = None,
        summary: str | None = None,
    ) -> ResumeEntity:
        values: dict[str, object] = {}
        for field, value in (
            ("name", name),
            ("target", target),
            ("blurb", blurb),
            ("summary", summary),
        ):
            if value is not None:
                values[field] = value
        updated = await self.uow.resumes.update(resume_id, user_id, values)
        if not updated:
            raise NotFoundError("简历不存在")
        await self.uow.commit()
        return await self.get(user_id, resume_id)

    async def archive(self, user_id: UUID, resume_id: UUID) -> None:
        archived = await self.uow.resumes.archive(resume_id, user_id)
        if not archived:
            raise NotFoundError("简历不存在")
        preferences = await self.uow.preferences.get_by_user_id(user_id)
        if preferences and preferences.current_resume_id == resume_id:
            await self.uow.preferences.update(
                user_id,
                {"current_resume_id": None, "current_draft_id": None},
            )
        await self.uow.commit()

    async def update_task(
        self,
        user_id: UUID,
        resume_id: UUID,
        task_key: str,
        *,
        done: bool | None = None,
        title: str | None = None,
        detail: str | None = None,
    ) -> ResumeTaskEntity:
        if not await self.uow.resumes.get_owned(resume_id, user_id):
            raise NotFoundError("简历不存在")
        values: dict[str, object] = {}
        if done is not None:
            values["done"] = done
        if title is not None:
            values["title"] = title
        if detail is not None:
            values["detail"] = detail
        task = await self.uow.resumes.update_task(resume_id, task_key, values)
        if not task:
            raise NotFoundError("任务不存在")
        await self.uow.commit()
        return task


class ResumeDraftServiceD:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def get(
        self, user_id: UUID, resume_id: UUID, draft_id: UUID
    ) -> ResumeDraftEntity:
        if not await self.uow.resumes.get_owned(resume_id, user_id):
            raise NotFoundError("简历不存在")
        draft = await self.uow.drafts.get_owned(draft_id, user_id)
        if not draft or draft.resume_id != resume_id:
            raise NotFoundError("简历版本不存在")
        return draft

    async def create(
        self,
        user_id: UUID,
        resume_id: UUID,
        *,
        label: str,
        from_draft_id: UUID | None,
        document_file_id: UUID | None,
        body_text: str | None,
        summary: str | None,
        sections: list[ResumeSectionEntity] | None,
    ) -> ResumeDraftEntity:
        resume = await self.uow.resumes.get_owned(resume_id, user_id)
        if not resume:
            raise NotFoundError("简历不存在")

        source = None
        if from_draft_id:
            source = await self.uow.drafts.get_owned(from_draft_id, user_id)
            if not source or source.resume_id != resume_id:
                raise NotFoundError("源简历版本不存在")

        if document_file_id is not None:
            await FileServiceA(self.uow).validate_resume_document(
                user_id, document_file_id
            )
        if document_file_id is None and source is not None:
            document_file_id = source.document_file_id

        draft_sections = sections
        if draft_sections is None:
            draft_sections = source.sections if source else default_sections()

        draft = await self.uow.drafts.create(
            ResumeDraftEntity(
                id=uuid4(),
                resume_id=resume_id,
                label=label,
                summary=(
                    summary if summary is not None else (source.summary if source else "")
                ),
                body_text=(
                    body_text
                    if body_text is not None
                    else (source.body_text if source else "")
                ),
                document_file_id=document_file_id,
                document_updated_at=datetime.now(UTC) if document_file_id else None,
                source="editor",
                sections=draft_sections,
            )
        )
        await self.uow.commit()
        return draft

    async def update(
        self,
        user_id: UUID,
        resume_id: UUID,
        draft_id: UUID,
        *,
        label: str | None = None,
        summary: str | None = None,
        body_text: str | None = None,
        document_file_id: UUID | None = None,
        sections: list[ResumeSectionEntity] | None = None,
    ) -> ResumeDraftEntity:
        await self.get(user_id, resume_id, draft_id)
        values: dict[str, object] = {}
        if label is not None:
            values["label"] = label
        if summary is not None:
            values["summary"] = summary
        if body_text is not None:
            values["body_text"] = body_text
        if document_file_id is not None:
            await FileServiceA(self.uow).validate_resume_document(
                user_id, document_file_id
            )
            values["document_file_id"] = document_file_id
            values["document_updated_at"] = datetime.now(UTC)
        await self.uow.drafts.update(draft_id, user_id, values)
        if sections is not None:
            await self.uow.drafts.replace_sections(draft_id, sections)
        await self.uow.commit()
        return await self.get(user_id, resume_id, draft_id)

    async def delete(self, user_id: UUID, resume_id: UUID, draft_id: UUID) -> None:
        await self.get(user_id, resume_id, draft_id)
        if await self.uow.drafts.count_by_resume(resume_id) <= 1:
            raise ConflictError("至少保留一个简历版本")
        await self.uow.drafts.delete(draft_id, user_id)

        preferences = await self.uow.preferences.get_by_user_id(user_id)
        if preferences and preferences.current_draft_id == draft_id:
            remaining = await self.uow.drafts.list_by_resume(resume_id)
            next_id = remaining[0].id if remaining else None
            await self.uow.preferences.update(
                user_id, {"current_draft_id": next_id}
            )
        await self.uow.commit()
