from uuid import UUID, uuid4

import pytest

from app.core.errors import ConflictError
from app.domain.entities.resume import (
    ResumeDraftEntity,
    ResumeEntity,
    ResumeSectionEntity,
)
from app.domain.entities.user import PreferencesEntity
from app.schemas.resume import DraftOut
from app.services.resume_service import ResumeDraftServiceD, ResumeServiceD


class FakeResumeRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, ResumeEntity] = {}

    async def create(self, resume: ResumeEntity) -> ResumeEntity:
        self.items[resume.id] = resume
        return resume

    async def list_by_user(
        self, user_id: UUID, include_archived: bool = False
    ) -> list[ResumeEntity]:
        return [item for item in self.items.values() if item.user_id == user_id]

    async def get_owned(self, resume_id: UUID, user_id: UUID) -> ResumeEntity | None:
        item = self.items.get(resume_id)
        return item if item and item.user_id == user_id else None

    async def update(
        self, resume_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> ResumeEntity | None:
        item = self.items.get(resume_id)
        if not item or item.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item

    async def archive(self, resume_id: UUID, user_id: UUID) -> bool:
        item = self.items.get(resume_id)
        if not item or item.user_id != user_id:
            return False
        item.status = "archived"
        return True

    async def list_tasks(self, resume_id: UUID):
        return []

    async def update_task(self, resume_id: UUID, task_key: str, values):
        return None


class FakeDraftRepository:
    def __init__(self, resumes: FakeResumeRepository) -> None:
        self.resumes = resumes
        self.items: dict[UUID, ResumeDraftEntity] = {}

    async def create(self, draft: ResumeDraftEntity) -> ResumeDraftEntity:
        self.items[draft.id] = draft
        return draft

    async def list_by_resume(
        self, resume_id: UUID, include_sections: bool = False
    ) -> list[ResumeDraftEntity]:
        return [item for item in self.items.values() if item.resume_id == resume_id]

    async def list_by_resume_ids(
        self, resume_ids: list[UUID]
    ) -> dict[UUID, list[ResumeDraftEntity]]:
        result: dict[UUID, list[ResumeDraftEntity]] = {}
        for item in self.items.values():
            if item.resume_id in resume_ids:
                result.setdefault(item.resume_id, []).append(item)
        return result

    async def get_owned(
        self, draft_id: UUID, user_id: UUID
    ) -> ResumeDraftEntity | None:
        item = self.items.get(draft_id)
        if not item:
            return None
        resume = self.resumes.items.get(item.resume_id)
        return item if resume and resume.user_id == user_id else None

    async def count_by_resume(self, resume_id: UUID) -> int:
        return len([item for item in self.items.values() if item.resume_id == resume_id])

    async def update(
        self, draft_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> ResumeDraftEntity | None:
        item = await self.get_owned(draft_id, user_id)
        if not item:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item

    async def replace_sections(
        self, draft_id: UUID, sections: list[ResumeSectionEntity]
    ) -> None:
        item = self.items.get(draft_id)
        if item:
            item.sections = sections

    async def delete(self, draft_id: UUID, user_id: UUID) -> bool:
        item = await self.get_owned(draft_id, user_id)
        if not item:
            return False
        self.items.pop(draft_id, None)
        return True


class FakePreferenceRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, PreferencesEntity] = {}

    async def get_by_user_id(self, user_id: UUID) -> PreferencesEntity | None:
        return self.items.get(user_id)

    async def create(self, preferences: PreferencesEntity) -> PreferencesEntity:
        self.items[preferences.user_id] = preferences
        return preferences

    async def update(
        self, user_id: UUID, values: dict[str, object]
    ) -> PreferencesEntity | None:
        item = self.items.get(user_id)
        if not item:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.resumes = FakeResumeRepository()
        self.drafts = FakeDraftRepository(self.resumes)
        self.preferences = FakePreferenceRepository()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


@pytest.mark.asyncio
async def test_create_resume_creates_initial_draft_and_preferences() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()

    resume = await ResumeServiceD(uow).create(
        user_id=user_id,
        name="前端岗",
        target="前端 / Web 开发",
    )

    assert len(resume.drafts) == 1
    assert resume.drafts[0].label == "版本一"
    assert uow.preferences.items[user_id].current_resume_id == resume.id
    assert uow.preferences.items[user_id].current_draft_id == resume.drafts[0].id


@pytest.mark.asyncio
async def test_create_draft_copies_sections_from_source() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    resume = await ResumeServiceD(uow).create(user_id=user_id, name="前端岗", target=None)
    source = resume.drafts[0]

    draft = await ResumeDraftServiceD(uow).create(
        user_id,
        resume.id,
        label="版本二",
        from_draft_id=source.id,
        document_file_id=None,
        body_text=None,
        summary=None,
        sections=None,
    )

    assert draft.label == "版本二"
    assert [section.title for section in draft.sections] == [
        section.title for section in source.sections
    ]


@pytest.mark.asyncio
async def test_cannot_delete_last_draft() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    resume = await ResumeServiceD(uow).create(user_id=user_id, name="前端岗", target=None)

    with pytest.raises(ConflictError):
        await ResumeDraftServiceD(uow).delete(user_id, resume.id, resume.drafts[0].id)


@pytest.mark.asyncio
async def test_update_draft_saves_body_and_sections() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    resume = await ResumeServiceD(uow).create(user_id=user_id, name="前端岗", target=None)
    draft_id = resume.drafts[0].id

    draft = await ResumeDraftServiceD(uow).update(
        user_id,
        resume.id,
        draft_id,
        body_text="hello world",
        sections=[ResumeSectionEntity(title="个人信息", before_text="", after_text="林晚宁")],
    )

    assert draft.body_text == "hello world"
    assert draft.sections[0].title == "个人信息"
    assert DraftOut.from_entity(draft).wordCount == 10
