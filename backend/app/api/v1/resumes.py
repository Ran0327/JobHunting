from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_current_user, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.resume import ResumeSectionEntity
from app.domain.entities.user import UserEntity
from app.schemas.resume import (
    DraftCreate,
    DraftOut,
    DraftUpdate,
    ResumeCreate,
    ResumeDetailOut,
    ResumeOut,
    ResumeUpdate,
    SectionIn,
    TaskOut,
    TaskUpdate,
)
from app.services.resume_service import (
    ResumeDraftServiceD,
    ResumeServiceA,
    ResumeServiceD,
)

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.get("", response_model=list[ResumeOut])
async def list_resumes(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[ResumeOut]:
    resumes = await ResumeServiceA(uow).list(current_user.id)
    return [ResumeOut.from_entity(resume) for resume in resumes]


@router.post("", response_model=ResumeDetailOut, status_code=status.HTTP_201_CREATED)
async def create_resume(
    payload: ResumeCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ResumeDetailOut:
    resume = await ResumeServiceD(uow).create(
        user_id=current_user.id,
        name=payload.name,
        target=payload.target,
    )
    return ResumeDetailOut.from_entity(resume)


@router.get("/{resume_id}", response_model=ResumeDetailOut)
async def get_resume(
    resume_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ResumeDetailOut:
    resume = await ResumeServiceA(uow).get(current_user.id, resume_id)
    return ResumeDetailOut.from_entity(resume)


@router.patch("/{resume_id}", response_model=ResumeDetailOut)
async def update_resume(
    resume_id: UUID,
    payload: ResumeUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ResumeDetailOut:
    data = payload.model_dump(exclude_unset=True)
    resume = await ResumeServiceA(uow).update(
        current_user.id,
        resume_id,
        name=data.get("name"),
        target=data.get("target"),
        blurb=data.get("blurb"),
        summary=data.get("summary"),
    )
    return ResumeDetailOut.from_entity(resume)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_resume(
    resume_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await ResumeServiceA(uow).archive(current_user.id, resume_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{resume_id}/drafts", response_model=list[DraftOut])
async def list_drafts(
    resume_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[DraftOut]:
    resume = await ResumeServiceA(uow).get(current_user.id, resume_id)
    return [DraftOut.from_entity(draft) for draft in resume.drafts]


@router.post(
    "/{resume_id}/drafts",
    response_model=DraftOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_draft(
    resume_id: UUID,
    payload: DraftCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> DraftOut:
    draft = await ResumeDraftServiceD(uow).create(
        current_user.id,
        resume_id,
        label=payload.label,
        from_draft_id=payload.fromDraftId,
        document_file_id=payload.documentFileId,
        body_text=payload.bodyText,
        summary=payload.summary,
        sections=_sections(payload.sections),
    )
    return DraftOut.from_entity(draft)


@router.get("/{resume_id}/drafts/{draft_id}", response_model=DraftOut)
async def get_draft(
    resume_id: UUID,
    draft_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> DraftOut:
    draft = await ResumeDraftServiceD(uow).get(current_user.id, resume_id, draft_id)
    return DraftOut.from_entity(draft)


@router.patch("/{resume_id}/drafts/{draft_id}", response_model=DraftOut)
async def update_draft(
    resume_id: UUID,
    draft_id: UUID,
    payload: DraftUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> DraftOut:
    data = payload.model_dump(exclude_unset=True)
    draft = await ResumeDraftServiceD(uow).update(
        current_user.id,
        resume_id,
        draft_id,
        label=data.get("label"),
        summary=data.get("summary"),
        body_text=data.get("bodyText"),
        document_file_id=data.get("documentFileId"),
        sections=_sections(payload.sections),
    )
    return DraftOut.from_entity(draft)


@router.delete(
    "/{resume_id}/drafts/{draft_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_draft(
    resume_id: UUID,
    draft_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await ResumeDraftServiceD(uow).delete(current_user.id, resume_id, draft_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{resume_id}/tasks/{task_key}", response_model=TaskOut)
async def update_task(
    resume_id: UUID,
    task_key: str,
    payload: TaskUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> TaskOut:
    data = payload.model_dump(exclude_unset=True)
    task = await ResumeServiceA(uow).update_task(
        current_user.id,
        resume_id,
        task_key,
        done=data.get("done"),
        title=data.get("title"),
        detail=data.get("detail"),
    )
    return TaskOut.from_entity(task)


def _sections(
    sections: list[SectionIn] | None,
) -> list[ResumeSectionEntity] | None:
    if sections is None:
        return None
    return [
        ResumeSectionEntity(
            title=section.title,
            before_text=section.beforeText,
            after_text=section.afterText,
            position=position,
        )
        for position, section in enumerate(sections)
    ]
