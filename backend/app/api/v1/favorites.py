from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_current_user, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.job import JobOut
from app.services.job_service import FavoriteServiceA

router = APIRouter(prefix="/favorites", tags=["favorites"])


@router.get("/jobs", response_model=list[JobOut])
async def list_favorites(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[JobOut]:
    jobs = await FavoriteServiceA(uow).list_favorites(current_user.id)
    return [JobOut.from_entity(job) for job in jobs]


@router.put("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def add_favorite(
    job_id: str,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await FavoriteServiceA(uow).add(current_user.id, job_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_favorite(
    job_id: str,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await FavoriteServiceA(uow).remove(current_user.id, job_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
