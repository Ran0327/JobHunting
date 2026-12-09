import json
import logging
from uuid import UUID

from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.job import JobEntity
from app.integrations.llm.base import ChatMessage, LLMProvider
from app.integrations.llm.factory import get_llm

settings = get_settings()
logger = logging.getLogger(__name__)

RELATED_KEYWORDS: dict[str, list[str]] = {
    "大模型": ["大模型应用开发", "大模型算法", "LLM 应用工程师", "AI 应用工程师"],
    "llm": ["大模型应用开发", "大模型算法", "LLM 应用工程师", "AI 应用工程师"],
    "算法": ["算法工程师", "机器学习工程师", "自然语言处理", "大模型算法"],
    "前端": ["前端开发", "Web 前端", "全栈工程师"],
    "python": ["Python 开发", "后端开发", "服务端开发"],
    "数据": ["数据分析", "数据开发", "算法工程师"],
    "产品": ["产品经理", "AI 产品经理", "产品助理"],
}


class JobServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def list_all(self) -> list[JobEntity]:
        return await self.uow.jobs.list_all()

    async def get(self, job_id: str) -> JobEntity:
        job = await self.uow.jobs.get(job_id)
        if not job:
            raise NotFoundError("职位不存在")
        return job


class FavoriteServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def list_favorites(self, user_id: UUID) -> list[JobEntity]:
        job_ids = await self.uow.favorites.list_job_ids(user_id)
        return await self.uow.jobs.list_by_ids(job_ids)

    async def add(self, user_id: UUID, job_id: str) -> None:
        if not await self.uow.jobs.get(job_id):
            raise NotFoundError("职位不存在")
        await self.uow.favorites.add(user_id, job_id)
        await self.uow.commit()

    async def remove(self, user_id: UUID, job_id: str) -> None:
        await self.uow.favorites.remove(user_id, job_id)
        await self.uow.commit()


class JobServiceD:
    def __init__(self, uow: UnitOfWork, llm: LLMProvider | None = None) -> None:
        self.uow = uow
        self.llm = llm or get_llm()

    async def ingest(self, entities: list[JobEntity]) -> tuple[int, int]:
        unique: dict[tuple[str, str], JobEntity] = {}
        for item in entities:
            if not item.external_id:
                continue
            unique[(item.source, item.external_id)] = item
        inserted, updated = await self.uow.jobs.upsert_collected(
            list(unique.values())
        )
        await self.uow.commit()
        return inserted, updated

    async def plan(
        self,
        *,
        query: str,
        direction: str,
        city: str,
        keywords: list[str],
    ) -> list[str]:
        base: list[str] = []
        for value in [*keywords, query, direction]:
            text = value.strip()
            if text and text not in base:
                base.append(text)

        expanded = list(base)
        expanded.extend(self._rule_expand(" ".join(base)))

        if settings.llm_provider != "mock":
            try:
                expanded.extend(
                    await self._llm_expand(base, query, direction, city)
                )
            except Exception:
                logger.warning("岗位关键词扩展失败，回退到规则扩展", exc_info=True)

        result: list[str] = []
        seen: set[str] = set()
        for item in expanded:
            key = item.strip().lower()
            if key and key not in seen:
                seen.add(key)
                result.append(item.strip())
        return result[:6] or ["大模型算法"]

    @staticmethod
    def _rule_expand(text: str) -> list[str]:
        lowered = text.lower()
        result: list[str] = []
        for key, values in RELATED_KEYWORDS.items():
            if key in lowered:
                result.extend(values)
        return result

    async def _llm_expand(
        self,
        base: list[str],
        query: str,
        direction: str,
        city: str,
    ) -> list[str]:
        prompt = (
            "你是招聘岗位检索助手。用户在求职网站筛选了岗位，请据此扩展 3-6 个"
            "适合在招聘网站搜索的中文关键词，覆盖同义说法和相关方向。"
            "只输出 JSON 字符串数组，不要输出任何解释。\n"
            f"城市：{city}\n搜索词：{query}\n方向：{direction}\n"
            f"已知关键词：{'、'.join(base) or '无'}"
        )
        chunks: list[str] = []
        async for token in self.llm.stream(
            [
                ChatMessage(role="system", content="只输出 JSON 数组。"),
                ChatMessage(role="user", content=prompt),
            ],
            session_id="job-collect-plan",
        ):
            chunks.append(token)
        text = "".join(chunks).strip()
        start = text.find("[")
        end = text.rfind("]")
        if start < 0 or end <= start:
            return []
        try:
            data = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return []
        if not isinstance(data, list):
            return []
        return [str(item).strip() for item in data if str(item).strip()]
