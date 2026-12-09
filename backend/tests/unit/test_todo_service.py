import json
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.core.errors import AppError
from app.domain.entities.application import ApplicationEntity, InterviewRoundEntity
from app.domain.entities.job import JobEntity
from app.domain.entities.resume import ResumeEntity, ResumeTaskEntity
from app.domain.entities.todo import DailyTodoEntity
from app.integrations.llm.base import ChatMessage
from app.services.todo_service import TodoServiceA, TodoSuggestionServiceD


class FakeTodoRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, DailyTodoEntity] = {}

    async def list_by_date(self, user_id, todo_date):
        return sorted(
            (
                item
                for item in self.items.values()
                if item.user_id == user_id and item.todo_date == todo_date
            ),
            key=lambda item: item.position,
        )

    async def get_owned(self, todo_id, user_id):
        item = self.items.get(todo_id)
        return item if item and item.user_id == user_id else None

    async def next_position(self, user_id, todo_date):
        positions = [
            item.position
            for item in self.items.values()
            if item.user_id == user_id and item.todo_date == todo_date
        ]
        return max(positions, default=-1) + 1

    async def create(self, todo):
        self.items[todo.id] = todo
        return todo

    async def update(self, todo_id, user_id, values):
        item = self.items.get(todo_id)
        if not item or item.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item

    async def delete(self, todo_id, user_id):
        item = self.items.get(todo_id)
        if not item or item.user_id != user_id:
            return False
        del self.items[todo_id]
        return True


class FakeApplicationRepository:
    def __init__(self, site_count: int = 0) -> None:
        self.site_count = site_count
        self.items: list[ApplicationEntity] = []

    async def count_applied_on(self, user_id, applied_on):
        return self.site_count

    async def list_all_for_user(self, user_id):
        return self.items


class FakeRoundRepository:
    def __init__(self) -> None:
        self.rows: list[tuple[InterviewRoundEntity, ApplicationEntity]] = []

    async def list_for_applications(self, application_ids):
        return {}

    async def upcoming(self, user_id, from_date):
        return self.rows


class FakeJobRepository:
    def __init__(self) -> None:
        self.items: dict[str, JobEntity] = {}

    async def list_by_ids(self, job_ids):
        return [self.items[job_id] for job_id in job_ids if job_id in self.items]


class FakeResumeRepository:
    def __init__(self) -> None:
        self.items: list[ResumeEntity] = []
        self.tasks: dict[UUID, list[ResumeTaskEntity]] = {}

    async def list_by_user(self, user_id):
        return self.items

    async def list_tasks(self, resume_id):
        return self.tasks.get(resume_id, [])


class FakeUnitOfWork:
    def __init__(self, site_count: int = 0) -> None:
        self.todos = FakeTodoRepository()
        self.applications = FakeApplicationRepository(site_count)
        self.rounds = FakeRoundRepository()
        self.jobs = FakeJobRepository()
        self.resumes = FakeResumeRepository()
        self.commits = 0

    async def commit(self):
        self.commits += 1


class FakeLLM:
    def __init__(self, payload: list[dict[str, str]]) -> None:
        self.payload = payload

    async def stream(
        self, messages: list[ChatMessage], session_id: str | None = None
    ) -> AsyncIterator[str]:
        text = json.dumps(self.payload, ensure_ascii=False)
        yield text[: len(text) // 2]
        yield text[len(text) // 2 :]


def make_application(**overrides) -> ApplicationEntity:
    values = {
        "id": uuid4(),
        "user_id": uuid4(),
        "job_id": "acme",
        "stage": "applied",
        "viewed": False,
        "note": "",
        "next_action": "",
        "when_text": "",
        "next_interview_at": None,
        "next_interview_time": None,
        "position": 0,
        "resume_id": None,
        "draft_id": None,
        "name_style_id": None,
        "resume_name_snapshot": None,
        "draft_label_snapshot": None,
        "file_name_snapshot": None,
        "applied_at": date.today() - timedelta(days=5),
        "created_at": datetime.now(UTC),
    }
    values.update(overrides)
    return ApplicationEntity(**values)


def make_job() -> JobEntity:
    return JobEntity(
        id="acme",
        title="前端开发工程师",
        company="澄光智能",
        size="",
        commute="",
        family="",
        salary="",
        employment="direct",
        recruit="campus",
        tags=[],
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
        recommend=False,
        parts=[],
    )


@pytest.mark.asyncio
async def test_apply_todo_uses_site_and_manual_counts():
    uow = FakeUnitOfWork(site_count=2)
    service = TodoServiceA(uow)

    created = await service.create(
        uuid4(),
        title="今天投 5 份",
        kind="apply",
        target_count=5,
        manual_count=0,
        note="",
        todo_date=date.today(),
    )
    assert created.current_count == 2
    assert created.done is False

    updated = await service.update(
        created.todo.user_id,
        created.todo.id,
        manual_count=3,
    )
    assert updated.current_count == 5
    assert updated.done is True


@pytest.mark.asyncio
async def test_manual_todo_can_be_checked_and_cannot_set_target():
    uow = FakeUnitOfWork()
    service = TodoServiceA(uow)
    user_id = uuid4()

    created = await service.create(
        user_id,
        title="整理作品链接",
        kind="manual",
        target_count=99,
        manual_count=3,
        note="",
        todo_date=date.today(),
    )
    assert created.todo.target_count == 1
    assert created.todo.manual_count == 0

    updated = await service.update(user_id, created.todo.id, done=True)
    assert updated.done is True
    assert updated.current_count == 1


@pytest.mark.asyncio
async def test_apply_target_must_be_positive():
    service = TodoServiceA(FakeUnitOfWork())
    with pytest.raises(AppError):
        await service.create(
            uuid4(),
            title="今天投简历",
            kind="apply",
            target_count=0,
            manual_count=0,
            note="",
            todo_date=date.today(),
        )


@pytest.mark.asyncio
async def test_list_day_summary_and_done_items_last():
    uow = FakeUnitOfWork(site_count=4)
    user_id = uuid4()
    uow.todos.items = {
        uuid4(): DailyTodoEntity(
            id=uuid4(),
            user_id=user_id,
            todo_date=date.today(),
            title="已完成",
            kind="manual",
            target_count=1,
            manual_count=0,
            done=True,
            note="",
            position=0,
        ),
        uuid4(): DailyTodoEntity(
            id=uuid4(),
            user_id=user_id,
            todo_date=date.today(),
            title="待完成",
            kind="manual",
            target_count=1,
            manual_count=0,
            done=False,
            note="",
            position=1,
        ),
    }
    view = await TodoServiceA(uow).list_day(user_id, date.today())
    assert view.total == 2
    assert view.done_count == 1
    assert view.pending == 1
    assert view.rate == 50
    assert view.items[-1].todo.title == "已完成"


@pytest.mark.asyncio
async def test_suggestions_use_ai_analysis_and_evidence():
    user_id = uuid4()
    uow = FakeUnitOfWork()
    application = make_application(user_id=user_id)
    uow.applications.items = [application]
    uow.jobs.items["acme"] = make_job()

    resume_id = uuid4()
    task = ResumeTaskEntity(
        id=uuid4(),
        resume_id=resume_id,
        task_key="portfolio",
        title="补作品链接",
        detail="补上 GitHub 和项目链接",
        done=False,
        position=0,
    )
    uow.resumes.items = [
        ResumeEntity(
            id=resume_id,
            user_id=user_id,
            name="前端岗",
            target="前端",
            blurb="",
            summary="",
            status="active",
        )
    ]
    uow.resumes.tasks[resume_id] = [task]

    llm = FakeLLM(
        [
            {
                "key": f"unviewed-{application.id}",
                "title": "跟进澄光智能投递",
                "reason": "已经投了几天，确认是否被查看。",
            },
            {
                "key": f"resume-task-{task.id}",
                "title": "补齐作品链接",
                "reason": "简历还缺项目链接。",
            },
            {
                "key": "set-apply-target",
                "title": "今天投 5 份",
                "reason": "给自己一个明确的投递目标。",
            },
        ]
    )
    suggestions = await TodoSuggestionServiceD(uow, llm).suggest(user_id)

    assert len(suggestions) == 3
    assert [item.source for item in suggestions] == ["ai", "ai", "ai"]
    assert suggestions[0].title == "跟进澄光智能投递"
    assert suggestions[0].evidence == [f"application:{application.id}"]
    assert suggestions[2].kind == "apply"
    assert suggestions[2].target_count == 5


@pytest.mark.asyncio
async def test_suggestions_fall_back_when_ai_evidence_is_invalid():
    user_id = uuid4()
    uow = FakeUnitOfWork()
    application = make_application(user_id=user_id)
    uow.applications.items = [application]
    uow.jobs.items["acme"] = make_job()

    llm = FakeLLM(
        [
            {
                "key": "not-a-real-candidate",
                "title": "编造的待办",
                "reason": "使用了不存在的数据。",
            }
        ]
    )
    suggestions = await TodoSuggestionServiceD(uow, llm).suggest(user_id)

    assert suggestions
    assert all(item.source == "rules" for item in suggestions)
    assert all("编造的待办" != item.title for item in suggestions)
