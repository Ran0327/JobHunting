from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.job import JobFavorite


class FavoriteRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_job_ids(self, user_id: UUID) -> list[str]:
        rows = await self.session.scalars(
            select(JobFavorite.job_id)
            .where(JobFavorite.user_id == user_id)
            .order_by(JobFavorite.created_at.desc())
        )
        return list(rows)

    async def add(self, user_id: UUID, job_id: str) -> None:
        row = await self.session.get(JobFavorite, {"user_id": user_id, "job_id": job_id})
        if not row:
            self.session.add(JobFavorite(user_id=user_id, job_id=job_id))
            await self.session.flush()

    async def remove(self, user_id: UUID, job_id: str) -> None:
        await self.session.execute(
            delete(JobFavorite).where(
                JobFavorite.user_id == user_id,
                JobFavorite.job_id == job_id,
            )
        )
