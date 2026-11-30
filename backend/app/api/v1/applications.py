from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import get_current_user, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.application import (
    ApplicationCreate,
    ApplicationListOut,
    ApplicationOut,
    ApplicationSummaryOut,
    ApplicationUpdate,
    MoveRequest,
    RoundIn,
    RoundOut,
    RoundUpdate,
    UpcomingOut,
)
from app.services.application_service import (
    STAGES,
    ApplicationProgressServiceD,
    ApplicationServiceA,
)

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=ApplicationListOut)
async def list_applications(
    stage: str | None = None,
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50, alias="pageSize"),
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ApplicationListOut:
    views, total = await ApplicationServiceA(uow).list_applications(
        current_user.id,
        stage=stage,
        keyword=keyword,
        page=page,
        page_size=page_size,
    )
    return ApplicationListOut(
        items=[ApplicationOut.from_view(view) for view in views],
        total=total,
        page=page,
        pageSize=page_size,
    )


@router.get("/summary", response_model=ApplicationSummaryOut)
async def application_summary(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ApplicationSummaryOut:
    counts, total, offers, upcoming = await ApplicationProgressServiceD(uow).summary(
        current_user.id
    )
    normalized = {stage: counts.get(stage, 0) for stage in STAGES}
    return ApplicationSummaryOut(
        total=total,
        active=total - normalized["rejected"],
        offers=offers,
        counts=normalized,
        upcomingInterviews=[UpcomingOut.from_view(item) for item in upcoming],
    )


@router.get("/{application_id}", response_model=ApplicationOut)
async def get_application(
    application_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ApplicationOut:
    view = await ApplicationServiceA(uow).get(current_user.id, application_id)
    return ApplicationOut.from_view(view)


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def create_application(
    payload: ApplicationCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ApplicationOut:
    view = await ApplicationServiceA(uow).create(
        current_user.id,
        job_id=payload.jobId,
        resume_id=payload.resumeId,
        draft_id=payload.draftId,
        name_style_id=payload.nameStyleId,
        note=payload.note,
    )
    return ApplicationOut.from_view(view)


@router.patch("/{application_id}", response_model=ApplicationOut)
async def update_application(
    application_id: UUID,
    payload: ApplicationUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ApplicationOut:
    data = payload.model_dump(exclude_unset=True)
    view = await ApplicationServiceA(uow).update(
        current_user.id,
        application_id,
        note=data.get("note"),
        next_action=data.get("nextAction"),
        when_text=data.get("whenText"),
        viewed=data.get("viewed"),
    )
    return ApplicationOut.from_view(view)


@router.patch("/{application_id}/stage", response_model=ApplicationOut)
async def move_stage(
    application_id: UUID,
    payload: MoveRequest,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ApplicationOut:
    view = await ApplicationServiceA(uow).move(
        current_user.id,
        application_id,
        stage=payload.stage,
        position=payload.position,
    )
    return ApplicationOut.from_view(view)


@router.patch("/{application_id}/position", response_model=ApplicationOut)
async def move_position(
    application_id: UUID,
    payload: MoveRequest,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ApplicationOut:
    view = await ApplicationServiceA(uow).move(
        current_user.id,
        application_id,
        stage=payload.stage,
        position=payload.position,
    )
    return ApplicationOut.from_view(view)


@router.get("/{application_id}/rounds", response_model=list[RoundOut])
async def list_rounds(
    application_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[RoundOut]:
    rounds = await ApplicationServiceA(uow).list_rounds(
        current_user.id, application_id
    )
    return [RoundOut.from_entity(round_entity) for round_entity in rounds]


@router.post(
    "/{application_id}/rounds",
    response_model=RoundOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_round(
    application_id: UUID,
    payload: RoundIn,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> RoundOut:
    round_entity = await ApplicationServiceA(uow).create_round(
        current_user.id,
        application_id,
        name=payload.name,
        scheduled_date=payload.date,
        scheduled_time=payload.time,
        mode=payload.mode,
        interviewer=payload.interviewer,
        place=payload.place,
        note=payload.note,
        status=payload.status,
        result=payload.result,
        review=payload.review.model_dump(),
    )
    return RoundOut.from_entity(round_entity)


@router.patch(
    "/{application_id}/rounds/{round_id}",
    response_model=RoundOut,
)
async def update_round(
    application_id: UUID,
    round_id: UUID,
    payload: RoundUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> RoundOut:
    data = payload.model_dump(exclude_unset=True)
    values: dict[str, object] = {}
    field_map = {
        "name": "name",
        "position": "position",
        "date": "scheduled_date",
        "time": "scheduled_time",
        "mode": "mode",
        "interviewer": "interviewer",
        "place": "place",
        "note": "note",
        "status": "status",
        "result": "result",
    }
    for key, field in field_map.items():
        if key in data:
            if key == "status" and data[key] is None:
                continue
            values[field] = data[key]
    if payload.review is not None:
        values.update(
            {
                "review_questions": payload.review.questions,
                "review_answers": payload.review.answers,
                "review_problems": payload.review.problems,
                "review_gaps": payload.review.gaps,
                "review_feedback": payload.review.feedback,
                "review_prepare": payload.review.prepare,
            }
        )
    round_entity = await ApplicationServiceA(uow).update_round(
        current_user.id,
        application_id,
        round_id,
        values=values,
    )
    return RoundOut.from_entity(round_entity)


@router.delete(
    "/{application_id}/rounds/{round_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_round(
    application_id: UUID,
    round_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await ApplicationServiceA(uow).delete_round(
        current_user.id, application_id, round_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
