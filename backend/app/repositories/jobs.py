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
        )
