from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.legacy import LegacyImportResult, LegacyStateIn
from app.services.legacy_import_service import LegacyImportServiceD

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post(
    "/legacy-state",
    response_model=LegacyImportResult,
    status_code=status.HTTP_201_CREATED,
)
async def import_legacy_state(
    payload: LegacyStateIn,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> LegacyImportResult:
    return await LegacyImportServiceD(uow).import_state(current_user.id, payload)
