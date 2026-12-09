import json
from collections.abc import AsyncIterator

import pytest

from app.domain.entities.job import JobEntity
from app.integrations.llm.base import ChatMessage
from app.services import job_service
from app.services.job_service import JobServiceD


class FakeJobRepository:
    def __init__(self) -> None:
        self.calls: list[list[JobEntity]] = []

    async def upsert_collected(self, items: list[JobEntity]) -> tuple[int, int]:
        self.calls.append(items)
        return 1, 1


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.jobs = FakeJobRepository()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakeLLM:
    def __init__(self, payload: list[str]) -> None:
        self.payload = payload

    async def stream(
        self, messages: list[ChatMessage], session_id: str | None = None
    ) -> AsyncIterator[str]:
        text = json.dumps(self.payload, ensure_ascii=False)
        yield text[: len(text) // 2]
        yield text[len(text) // 2 :]


def make_job(external_id: str = "job-1") -> JobEntity:
    return JobEntity(
        id=f"boss-{external_id}",
        title="大模型应用开发工程师",
        company="某公司",
        size="",
        commute="北京",
        family="",
        salary="10-12K",
        employment="direct",
        recruit="social",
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
        source="boss",
        external_id=external_id,
    )


@pytest.mark.asyncio
async def test_ingest_dedupes_and_commits_once():
    uow = FakeUnitOfWork()
    service = JobServiceD(uow)

    inserted, updated = await service.ingest(
        [make_job("job-1"), make_job("job-1"), make_job("job-2")]
    )

    assert (inserted, updated) == (1, 1)
    assert uow.commits == 1
    assert len(uow.jobs.calls) == 1
    assert {item.external_id for item in uow.jobs.calls[0]} == {"job-1", "job-2"}


def test_rule_expand_matches_related_keywords():
    keywords = JobServiceD._rule_expand("大模型应用开发")
    assert "大模型算法" in keywords
    assert "AI 应用工程师" in keywords


@pytest.mark.asyncio
async def test_plan_merges_llm_and_rule_keywords(monkeypatch):
    monkeypatch.setattr(job_service.settings, "llm_provider", "openai_compatible")
    service = JobServiceD(
        FakeUnitOfWork(),
        FakeLLM(["大模型应用开发", "LLM 应用工程师"]),
    )

    keywords = await service.plan(
        query="大模型应用开发",
        direction="",
        city="北京",
        keywords=[],
    )

    assert keywords[0] == "大模型应用开发"
    assert "LLM 应用工程师" in keywords
    assert "大模型算法" in keywords
    assert len(keywords) <= 6


@pytest.mark.asyncio
async def test_plan_falls_back_when_nothing_provided(monkeypatch):
    monkeypatch.setattr(job_service.settings, "llm_provider", "mock")

    keywords = await JobServiceD(FakeUnitOfWork()).plan(
        query="",
        direction="",
        city="北京",
        keywords=[],
    )

    assert keywords == ["大模型算法"]
