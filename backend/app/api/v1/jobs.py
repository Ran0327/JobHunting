from fastapi import APIRouter, Depends, Header

from app.api.deps import get_uow
from app.core.config import get_settings
from app.core.errors import ForbiddenError
from app.db.uow import UnitOfWork
from app.schemas.job import (
    JobCollectPlanRequest,
    JobCollectPlanResult,
    JobIngestRequest,
    JobIngestResult,
    JobOut,
)
from app.services.job_service import JobServiceA, JobServiceD

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
async def list_jobs(uow: UnitOfWork = Depends(get_uow)) -> list[JobOut]:
    jobs = await JobServiceA(uow).list_all()
    return [JobOut.from_entity(job) for job in jobs]


@router.post("/ingest", response_model=JobIngestResult)
async def ingest_jobs(
    payload: JobIngestRequest,
    x_ingest_token: str = Header(default=""),
    uow: UnitOfWork = Depends(get_uow),
) -> JobIngestResult:
    settings = get_settings()
    if not settings.ingest_token or x_ingest_token != settings.ingest_token:
        raise ForbiddenError("采集令牌无效")
    entities = [item.to_entity(payload.source) for item in payload.items]
    inserted, updated = await JobServiceD(uow).ingest(entities)
    return JobIngestResult(
        received=len(payload.items),
        inserted=inserted,
        updated=updated,
    )


@router.post("/collect/plan", response_model=JobCollectPlanResult)
async def plan_collection(
    payload: JobCollectPlanRequest,
    uow: UnitOfWork = Depends(get_uow),
) -> JobCollectPlanResult:
    keywords = await JobServiceD(uow).plan(
        query=payload.query,
        direction=payload.direction,
        city=payload.city,
        keywords=payload.keywords,
    )
    return JobCollectPlanResult(keywords=keywords)


@router.get("/{job_id}", response_model=JobOut)
async def get_job(job_id: str, uow: UnitOfWork = Depends(get_uow)) -> JobOut:
    job = await JobServiceA(uow).get(job_id)
    return JobOut.from_entity(job)
