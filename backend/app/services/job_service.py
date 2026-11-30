from uuid import UUID

from app.core.errors import NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.job import JobEntity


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
