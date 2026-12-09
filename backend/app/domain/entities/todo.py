from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID


@dataclass(slots=True)
class DailyTodoEntity:
    id: UUID
    user_id: UUID
    todo_date: date
    title: str
    kind: str
    target_count: int
    manual_count: int
    done: bool
    note: str
    position: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class TodoSuggestionEntity:
    key: str
    title: str
    reason: str
    kind: str
    target_count: int
    evidence: list[str] = field(default_factory=list)
    source: str = "rules"
