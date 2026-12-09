from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_current_user, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.todo import (
    TodoCreate,
    TodoDayOut,
    TodoOut,
    TodoSuggestionOut,
    TodoUpdate,
)
from app.services.todo_service import TodoServiceA, TodoSuggestionServiceD

router = APIRouter(prefix="/todos", tags=["todos"])


@router.get("/today", response_model=TodoDayOut)
async def today_todos(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> TodoDayOut:
    view = await TodoServiceA(uow).list_day(current_user.id, date.today())
    return TodoDayOut.from_view(view)


@router.get("/suggestions", response_model=list[TodoSuggestionOut])
async def todo_suggestions(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> list[TodoSuggestionOut]:
    suggestions = await TodoSuggestionServiceD(uow).suggest(current_user.id)
    return [TodoSuggestionOut.from_entity(item) for item in suggestions]


@router.post("", response_model=TodoOut, status_code=status.HTTP_201_CREATED)
async def create_todo(
    payload: TodoCreate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> TodoOut:
    view = await TodoServiceA(uow).create(
        current_user.id,
        title=payload.title,
        kind=payload.kind,
        target_count=payload.targetCount,
        manual_count=payload.manualCount,
        note=payload.note,
        todo_date=payload.date,
    )
    return TodoOut.from_view(view)


@router.patch("/{todo_id}", response_model=TodoOut)
async def update_todo(
    todo_id: UUID,
    payload: TodoUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> TodoOut:
    data = payload.model_dump(exclude_unset=True)
    view = await TodoServiceA(uow).update(
        current_user.id,
        todo_id,
        title=data.get("title"),
        target_count=data.get("targetCount"),
        manual_count=data.get("manualCount"),
        done=data.get("done"),
        note=data.get("note"),
    )
    return TodoOut.from_view(view)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(
    todo_id: UUID,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await TodoServiceA(uow).delete(current_user.id, todo_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
