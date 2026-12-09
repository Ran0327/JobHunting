from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.job import Job, JobSalaryPart
from app.domain.entities.job import JobEntity, JobPartEntity


class JobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_all(self) -> list[JobEntity]:
        rows = list(await self.session.scalars(select(Job).order_by(Job.id)))
        parts = await self._parts_for([row.id for row in rows])
        return [self._to_entity(row, parts.get(row.id, [])) for row in rows]

    async def get(self, job_id: str) -> JobEntity | None:
        row = await self.session.get(Job, job_id)
        if not row:
            return None
        parts = await self._parts_for([job_id])
        return self._to_entity(row, parts.get(job_id, []))

    async def list_by_ids(self, job_ids: list[str]) -> list[JobEntity]:
        if not job_ids:
            return []
        rows = list(await self.session.scalars(select(Job).where(Job.id.in_(job_ids))))
        by_id = {row.id: row for row in rows}
        parts = await self._parts_for(job_ids)
        return [
            self._to_entity(by_id[job_id], parts.get(job_id, []))
            for job_id in job_ids
            if job_id in by_id
        ]

    async def upsert_collected(self, items: list[JobEntity]) -> tuple[int, int]:
        if not items:
            return 0, 0
        external_ids = [item.external_id for item in items if item.external_id]
        existing: dict[tuple[str, str], Job] = {}
        if external_ids:
            rows = await self.session.scalars(
                select(Job).where(Job.external_id.in_(external_ids))
            )
            existing = {(row.source, row.external_id): row for row in rows}
        inserted = 0
        updated = 0
        now = datetime.now(UTC)
        for item in items:
            key = (item.source, item.external_id)
            row = existing.get(key)
            if row is None:
                row = Job(id=item.id, title=item.title, company=item.company)
                row.first_seen_at = item.first_seen_at or now
                self.session.add(row)
                existing[key] = row
                inserted += 1
            else:
                updated += 1
            self._apply_collected(row, item, now)
        return inserted, updated

    @staticmethod
    def _apply_collected(row: Job, item: JobEntity, now: datetime) -> None:
        row.title = item.title
        row.company = item.company
        row.size = item.size
        row.commute = item.commute
        row.family = item.family
        row.salary = item.salary
        row.employment = item.employment
        row.recruit = item.recruit
        row.tags = list(item.tags)
        row.reasons = list(item.reasons)
        row.gaps = list(item.gaps)
        row.duties = list(item.duties)
        row.aliases = list(item.aliases)
        row.conditions = list(item.conditions)
        row.negotiate = list(item.negotiate)
        row.rest = item.rest
        row.atmosphere = item.atmosphere
        row.insider = item.insider
        row.channel = item.channel
        row.channel_ok = item.channel_ok
        row.risk = item.risk
        row.risk_text = item.risk_text
        row.extra = item.extra
        row.recommend = item.recommend
        row.source = item.source
        row.external_id = item.external_id
        row.source_url = item.source_url
        row.jd = item.jd
        row.raw_json = item.raw_json
        row.last_seen_at = item.last_seen_at or now

    async def _parts_for(self, job_ids: list[str]) -> dict[str, list[JobPartEntity]]:
        if not job_ids:
            return {}
        rows = await self.session.scalars(
            select(JobSalaryPart)
            .where(JobSalaryPart.job_id.in_(job_ids))
            .order_by(JobSalaryPart.job_id, JobSalaryPart.position)
        )
        result: dict[str, list[JobPartEntity]] = {}
        for row in rows:
            result.setdefault(row.job_id, []).append(
                JobPartEntity(label=row.label, value=row.value)
            )
        return result

    @staticmethod
    def _to_entity(row: Job, parts: list[JobPartEntity]) -> JobEntity:
        return JobEntity(
            id=row.id,
            title=row.title,
            company=row.company,
            size=row.size,
            commute=row.commute,
            family=row.family,
            salary=row.salary,
            employment=row.employment,
            recruit=row.recruit,
            tags=list(row.tags),
            reasons=list(row.reasons),
            gaps=list(row.gaps),
            duties=list(row.duties),
            aliases=list(row.aliases),
            conditions=list(row.conditions),
            negotiate=list(row.negotiate),
            rest=row.rest,
            atmosphere=row.atmosphere,
            insider=row.insider,
            channel=row.channel,
            channel_ok=row.channel_ok,
            risk=row.risk,
            risk_text=row.risk_text,
            extra=row.extra,
            recommend=row.recommend,
            parts=parts,
            source=row.source,
            external_id=row.external_id,
            source_url=row.source_url,
            jd=row.jd,
            raw_json=dict(row.raw_json or {}),
            first_seen_at=row.first_seen_at,
            last_seen_at=row.last_seen_at,
        )
