from datetime import date, datetime
from uuid import UUID, uuid4

import pytest

from app.core.errors import ConflictError
from app.domain.entities.application import ApplicationEntity, InterviewRoundEntity
from app.domain.entities.job import JobEntity
from app.domain.entities.resume import ResumeDraftEntity, ResumeEntity
from app.services.application_service import (
    ApplicationProgressServiceD,
    ApplicationServiceA,
)


def make_job() -> JobEntity:
    return JobEntity(
        id="meituan",
        title="前端开发工程师",
        company="美团",
        size="万人以上",
        commute="",
        family="",
        salary="20-28k",
        employment="direct",
        recruit="campus",
        tags=["前端"],
        reasons=[],
        gaps=[],
        duties=[],
        aliases=[],
        conditions=[],
        negotiate=[],
        rest="",
        atmosphere="",
        insider="",
        channel="",
        channel_ok=True,
        risk="low",
        risk_text="",
        extra="",
        recommend=True,
        parts=[],
    )


class FakeJobRepository:
    def __init__(self) -> None:
        self.items = {"meituan": make_job()}

    async def get(self, job_id: str):
        return self.items.get(job_id)

    async def list_by_ids(self, job_ids: list[str]):
        return [self.items[job_id] for job_id in job_ids if job_id in self.items]


class FakeApplicationRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, ApplicationEntity] = {}

    async def list_by_user(self, user_id, *, stage=None, keyword=None, limit=50, offset=0):
        items = [item for item in self.items.values() if item.user_id == user_id]
        if stage:
            items = [item for item in items if item.stage == stage]
        return items[offset : offset + limit]

    async def count_by_user(self, user_id, *, stage=None, keyword=None):
        items = [item for item in self.items.values() if item.user_id == user_id]
        if stage:
            items = [item for item in items if item.stage == stage]
        return len(items)

    async def list_all_for_user(self, user_id):
        return [item for item in self.items.values() if item.user_id == user_id]

    async def get_owned(self, application_id, user_id):
        item = self.items.get(application_id)
        return item if item and item.user_id == user_id else None

    async def exists_for_job(self, user_id, job_id):
        return any(
            item.user_id == user_id and item.job_id == job_id
            for item in self.items.values()
        )

    async def create(self, application):
        self.items[application.id] = application
        return application

    async def update(self, application_id, user_id, values):
        item = self.items.get(application_id)
        if not item or item.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item

    async def shift_positions(self, user_id, stage):
        for item in self.items.values():
            if item.user_id == user_id and item.stage == stage:
                item.position += 1

    async def update_positions(self, rows):
        for application_id, stage, position in rows:
            item = self.items[application_id]
            item.stage = stage
            item.position = position

    async def count_by_stage(self, user_id):
        result: dict[str, int] = {}
        for item in self.items.values():
            if item.user_id == user_id:
                result[item.stage] = result.get(item.stage, 0) + 1
        return result


class FakeRoundRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, InterviewRoundEntity] = {}

    async def list_by_application(self, application_id):
        return [
            item for item in self.items.values() if item.application_id == application_id
        ]

    async def list_for_applications(self, application_ids):
        result: dict[UUID, list[InterviewRoundEntity]] = {}
        for item in self.items.values():
            if item.application_id in application_ids:
                result.setdefault(item.application_id, []).append(item)
        return result

    async def get_owned(self, round_id, user_id):
        return self.items.get(round_id)

    async def count_by_application(self, application_id):
        return len(await self.list_by_application(application_id))

    async def create(self, round_entity):
        self.items[round_entity.id] = round_entity
        return round_entity

    async def update(self, round_id, user_id, values):
        item = self.items.get(round_id)
        if not item:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item

    async def delete(self, round_id, user_id):
        return self.items.pop(round_id, None) is not None

    async def update_positions(self, rows):
        for round_id, position in rows:
            self.items[round_id].position = position

    async def upcoming(self, user_id, from_date):
        return []


class FakeResumeRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, ResumeEntity] = {}

    async def get_owned(self, resume_id, user_id):
        item = self.items.get(resume_id)
        return item if item and item.user_id == user_id else None


class FakeDraftRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, ResumeDraftEntity] = {}

    async def get_owned(self, draft_id, user_id):
        return self.items.get(draft_id)

    async def list_by_resume(self, resume_id):
        return [item for item in self.items.values() if item.resume_id == resume_id]


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.jobs = FakeJobRepository()
        self.applications = FakeApplicationRepository()
        self.rounds = FakeRoundRepository()
        self.resumes = FakeResumeRepository()
        self.drafts = FakeDraftRepository()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


def add_resume(uow: FakeUnitOfWork, user_id: UUID) -> tuple[UUID, UUID]:
    resume_id = uuid4()
    draft_id = uuid4()
    uow.resumes.items[resume_id] = ResumeEntity(
        id=resume_id,
        user_id=user_id,
        name="前端岗",
        target="前端",
        blurb="",
        summary="",
        status="active",
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    uow.drafts.items[draft_id] = ResumeDraftEntity(
        id=draft_id,
        resume_id=resume_id,
        label="版本一",
        summary="",
        body_text="",
        document_file_id=None,
        source="editor",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        sections=[],
    )
    return resume_id, draft_id


@pytest.mark.asyncio
async def test_create_application_saves_resume_snapshot() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    resume_id, draft_id = add_resume(uow, user_id)

    view = await ApplicationServiceA(uow).create(
        user_id,
        job_id="meituan",
        resume_id=resume_id,
        draft_id=draft_id,
        name_style_id="name-role",
    )

    assert view.application.stage == "applied"
    assert view.application.position == 0
    assert view.application.resume_name_snapshot == "前端岗"
    assert view.application.draft_label_snapshot == "版本一"
    assert view.application.applied_at == date.today()
    assert uow.commits == 1


@pytest.mark.asyncio
async def test_duplicate_application_is_rejected() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    service = ApplicationServiceA(uow)
    await service.create(
        user_id,
        job_id="meituan",
        resume_id=None,
        draft_id=None,
        name_style_id=None,
    )

    with pytest.raises(ConflictError):
        await service.create(
            user_id,
            job_id="meituan",
            resume_id=None,
            draft_id=None,
            name_style_id=None,
        )


@pytest.mark.asyncio
async def test_move_to_interview_creates_first_round() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    service = ApplicationServiceA(uow)
    view = await service.create(
        user_id,
        job_id="meituan",
        resume_id=None,
        draft_id=None,
        name_style_id=None,
    )

    moved = await service.move(
        user_id, view.application.id, stage="interview", position=0
    )

    assert moved.application.stage == "interview"
    assert len(moved.rounds) == 1
    assert moved.rounds[0].name == "第一轮面试"


@pytest.mark.asyncio
async def test_summary_counts() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    service = ApplicationServiceA(uow)
    first = await service.create(
        user_id,
        job_id="meituan",
        resume_id=None,
        draft_id=None,
        name_style_id=None,
    )
    await service.move(user_id, first.application.id, stage="offer", position=0)

    counts, total, offers, _ = await ApplicationProgressServiceD(uow).summary(user_id)

    assert total == 1
    assert offers == 1
    assert counts["offer"] == 1
