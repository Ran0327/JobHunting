from fastapi import APIRouter, Depends

from app.api.deps import get_uow
from app.db.uow import UnitOfWork
from app.schemas.job import JobOut
from app.services.job_service import JobServiceA

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
async def list_jobs(uow: UnitOfWork = Depends(get_uow)) -> list[JobOut]:
    jobs = await JobServiceA(uow).list_all()
    return [JobOut.from_entity(job) for job in jobs]


@router.get("/{job_id}", response_model=JobOut)
async def get_job(job_id: str, uow: UnitOfWork = Depends(get_uow)) -> JobOut:
    job = await JobServiceA(uow).get(job_id)
    return JobOut.from_entity(job)
