from datetime import datetime

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_uow
from app.core.errors import NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.integrations.browser.collector import collect_boss
from app.integrations.browser.session import create_or_get, destroy, get
from app.schemas.browser_collect import BrowserCollectRequest, BrowserCollectResult
from app.schemas.browser_session import BrowserSessionOut
from app.schemas.job import JobIngestItem
from app.services.job_service import JobServiceD

router = APIRouter(prefix="/browser", tags=["browser"])


def _to_out(data: dict) -> BrowserSessionOut:
    return BrowserSessionOut(
        novncPort=int(data["novnc_port"]),
        password=str(data["password"]),
        expiresAt=datetime.fromisoformat(data["expires_at"]),
    )


@router.post("/sessions", response_model=BrowserSessionOut)
async def create_session(
    _current_user: UserEntity = Depends(get_current_user),
) -> BrowserSessionOut:
    data = await create_or_get(_current_user.id)
    return _to_out(data)


@router.get("/sessions", response_model=BrowserSessionOut | None)
async def get_session(
    _current_user: UserEntity = Depends(get_current_user),
) -> BrowserSessionOut | None:
    data = await get(_current_user.id)
    return _to_out(data) if data else None


@router.delete("/sessions", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    _current_user: UserEntity = Depends(get_current_user),
) -> None:
    await destroy(_current_user.id)


@router.post(
    "/collect",
    response_model=BrowserCollectResult,
    status_code=status.HTTP_200_OK,
)
async def collect_from_browser(
    payload: BrowserCollectRequest,
    _current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> BrowserCollectResult:
    session = await get(_current_user.id)
    if not session:
        raise NotFoundError("请先启动云端浏览器")
    host = str(session.get("container_ip") or "")
    if not host:
        raise NotFoundError("云端浏览器尚未就绪，请稍后重试")

    records = await collect_boss(payload.model_dump(), host)

    items = []
    for record in records:
        external_id = str(record.get("externalId") or "").strip()[:56]
        title = str(record.get("title") or "").strip()[:160]
        if not external_id or not title:
            continue
        data = dict(record)
        data["externalId"] = external_id
        data["title"] = title
        data["tags"] = data.get("tags") or []
        data["welfare"] = data.get("welfare") or []
        try:
            items.append(JobIngestItem(**data).to_entity("boss"))
        except Exception:
            continue

    inserted, updated = await JobServiceD(uow).ingest(items)
    return BrowserCollectResult(
        received=len(records),
        inserted=inserted,
        updated=updated,
    )
