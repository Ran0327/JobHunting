from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import StreamingResponse

from app.api.deps import get_current_user, get_current_user_id, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.ai import MessageOut, StreamRequest, ThreadCreate, ThreadOut
from app.services.ai_service import AiChatServiceD, AiThreadServiceA

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/threads", response_model=list[ThreadOut])
async def list_threads(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[ThreadOut]:
    threads = await AiThreadServiceA(uow).list_threads(current_user.id)
    return [ThreadOut.from_entity(thread) for thread in threads]


@router.post(
    "/threads",
    response_model=ThreadOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_thread(
    payload: ThreadCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ThreadOut:
    thread = await AiThreadServiceA(uow).create_thread(
        current_user.id, payload.title
    )
    return ThreadOut.from_entity(thread)


@router.get("/threads/{thread_id}/messages", response_model=list[MessageOut])
async def list_messages(
    thread_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[MessageOut]:
    messages = await AiThreadServiceA(uow).list_messages(
        current_user.id, thread_id, limit=limit
    )
    return [MessageOut.from_entity(message) for message in messages]


@router.post("/threads/{thread_id}/messages/stream")
async def stream_message(
    thread_id: UUID,
    payload: StreamRequest,
    request: Request,
    user_id: UUID = Depends(get_current_user_id),
) -> StreamingResponse:
    service = AiChatServiceD()
    context = await service.prepare(
        user_id=user_id,
        thread_id=thread_id,
        content=payload.content,
        file_ids=payload.fileIds,
        client_message_id=payload.clientMessageId,
    )
    return StreamingResponse(
        service.stream(context, request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread(
    thread_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await AiThreadServiceA(uow).delete_thread(current_user.id, thread_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
