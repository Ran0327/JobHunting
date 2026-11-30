from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import get_current_user, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.community import (
    CommentCreate,
    CommentOut,
    CommunityItemOut,
    CommunityListOut,
    PostCreate,
    PostUpdate,
    ShareCreate,
)
from app.services.community_service import CommunityServiceA, ResumeShareServiceD

router = APIRouter(prefix="/community", tags=["community"])


@router.get("/items", response_model=CommunityListOut)
async def list_items(
    kind: str | None = None,
    category: str | None = None,
    mine: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50, alias="pageSize"),
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> CommunityListOut:
    views, total = await CommunityServiceA(uow).list_items(
        current_user.id,
        kind=kind,
        category=category,
        mine=mine,
        page=page,
        page_size=page_size,
    )
    return CommunityListOut(
        items=[CommunityItemOut.from_view(view) for view in views],
        total=total,
        page=page,
        pageSize=page_size,
    )


@router.get("/saves", response_model=CommunityListOut)
async def list_saves(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50, alias="pageSize"),
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> CommunityListOut:
    views, total = await CommunityServiceA(uow).list_saves(
        current_user.id, page=page, page_size=page_size
    )
    return CommunityListOut(
        items=[CommunityItemOut.from_view(view) for view in views],
        total=total,
        page=page,
        pageSize=page_size,
    )


@router.get("/items/{item_id}", response_model=CommunityItemOut)
async def get_item(
    item_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> CommunityItemOut:
    view = await CommunityServiceA(uow).get(current_user.id, item_id)
    return CommunityItemOut.from_view(view)


@router.post(
    "/shares",
    response_model=CommunityItemOut,
    status_code=status.HTTP_201_CREATED,
)
async def share_resume(
    payload: ShareCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> CommunityItemOut:
    view = await ResumeShareServiceD(uow).share(
        current_user.id,
        resume_id=payload.resumeId,
        draft_id=payload.draftId,
        excerpt=payload.excerpt,
        client_request_id=payload.clientRequestId,
    )
    return CommunityItemOut.from_view(view)


@router.post(
    "/posts",
    response_model=CommunityItemOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_post(
    payload: PostCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> CommunityItemOut:
    view = await CommunityServiceA(uow).create_post(
        current_user.id,
        title=payload.title,
        category=payload.category,
        body=payload.body,
        client_request_id=payload.clientRequestId,
    )
    return CommunityItemOut.from_view(view)


@router.patch("/items/{item_id}", response_model=CommunityItemOut)
async def update_post(
    item_id: UUID,
    payload: PostUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> CommunityItemOut:
    data = payload.model_dump(exclude_unset=True)
    view = await CommunityServiceA(uow).update_post(
        current_user.id,
        item_id,
        title=data.get("title"),
        category=data.get("category"),
        body=data.get("body"),
    )
    return CommunityItemOut.from_view(view)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await CommunityServiceA(uow).delete(current_user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/items/{item_id}/comments", response_model=list[CommentOut])
async def list_comments(
    item_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[CommentOut]:
    views = await CommunityServiceA(uow).list_comments(current_user.id, item_id)
    return [CommentOut.from_view(view) for view in views]


@router.post(
    "/items/{item_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    item_id: UUID,
    payload: CommentCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> CommentOut:
    view = await CommunityServiceA(uow).add_comment(
        current_user.id, item_id, payload.body
    )
    return CommentOut.from_view(view)


@router.delete(
    "/items/{item_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_comment(
    item_id: UUID,
    comment_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await CommunityServiceA(uow).delete_comment(
        current_user.id, item_id, comment_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/items/{item_id}/like", status_code=status.HTTP_204_NO_CONTENT)
async def like_item(
    item_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await CommunityServiceA(uow).like(current_user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/items/{item_id}/like", status_code=status.HTTP_204_NO_CONTENT)
async def unlike_item(
    item_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await CommunityServiceA(uow).unlike(current_user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/items/{item_id}/save", status_code=status.HTTP_204_NO_CONTENT)
async def save_item(
    item_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await CommunityServiceA(uow).save(current_user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/items/{item_id}/save", status_code=status.HTTP_204_NO_CONTENT)
async def unsave_item(
    item_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await CommunityServiceA(uow).unsave(current_user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
