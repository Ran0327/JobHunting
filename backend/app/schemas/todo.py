import datetime as dt
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities.todo import TodoSuggestionEntity
from app.services.todo_service import TodoDayView, TodoView


class TodoCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    kind: str = Field(default="manual", max_length=16)
    targetCount: int = Field(default=1, ge=0)
    manualCount: int = Field(default=0, ge=0)
    note: str = Field(default="", max_length=2000)
    date: dt.date | None = None


class TodoUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    targetCount: int | None = Field(default=None, ge=0)
    manualCount: int | None = Field(default=None, ge=0)
    done: bool | None = None
    note: str | None = Field(default=None, max_length=2000)


class TodoOut(BaseModel):
    id: UUID
    date: dt.date
    title: str
    kind: str
    targetCount: int
    manualCount: int
    currentCount: int
    done: bool
    note: str
    position: int
    createdAt: dt.datetime | None
    updatedAt: dt.datetime | None

    @classmethod
    def from_view(cls, view: TodoView) -> "TodoOut":
        todo = view.todo
        return cls(
            id=todo.id,
            date=todo.todo_date,
            title=todo.title,
            kind=todo.kind,
            targetCount=todo.target_count,
            manualCount=todo.manual_count,
            currentCount=view.current_count,
            done=view.done,
            note=todo.note,
            position=todo.position,
            createdAt=todo.created_at,
            updatedAt=todo.updated_at,
        )


class TodoSummaryOut(BaseModel):
    total: int
    done: int
    pending: int
    rate: int
    siteApplied: int


class TodoDayOut(BaseModel):
    date: dt.date
    items: list[TodoOut]
    summary: TodoSummaryOut

    @classmethod
    def from_view(cls, view: TodoDayView) -> "TodoDayOut":
        return cls(
            date=view.todo_date,
            items=[TodoOut.from_view(item) for item in view.items],
            summary=TodoSummaryOut(
                total=view.total,
                done=view.done_count,
                pending=view.pending,
                rate=view.rate,
                siteApplied=view.site_applied,
            ),
        )


class TodoSuggestionOut(BaseModel):
    key: str
    title: str
    reason: str
    kind: str
    targetCount: int
    source: str

    @classmethod
    def from_entity(cls, entity: TodoSuggestionEntity) -> "TodoSuggestionOut":
        return cls(
            key=entity.key,
            title=entity.title,
            reason=entity.reason,
            kind=entity.kind,
            targetCount=entity.target_count,
            source=entity.source,
        )
