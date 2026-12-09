from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.todo import DailyTodo
from app.domain.entities.todo import DailyTodoEntity


class DailyTodoRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_by_date(
        self, user_id: UUID, todo_date: date
    ) -> list[DailyTodoEntity]:
        rows = await self.session.scalars(
            select(DailyTodo)
            .where(DailyTodo.user_id == user_id, DailyTodo.todo_date == todo_date)
            .order_by(DailyTodo.position, DailyTodo.created_at)
        )
        return [self._to_entity(row) for row in rows]

    async def get_owned(
        self, todo_id: UUID, user_id: UUID
    ) -> DailyTodoEntity | None:
        row = await self.session.get(DailyTodo, todo_id)
        if not row or row.user_id != user_id:
            return None
        return self._to_entity(row)

    async def next_position(self, user_id: UUID, todo_date: date) -> int:
        current = await self.session.scalar(
            select(func.max(DailyTodo.position)).where(
                DailyTodo.user_id == user_id, DailyTodo.todo_date == todo_date
            )
        )
        return int(current or -1) + 1

    async def create(self, todo: DailyTodoEntity) -> DailyTodoEntity:
        row = DailyTodo(
            id=todo.id,
            user_id=todo.user_id,
            todo_date=todo.todo_date,
            title=todo.title,
            kind=todo.kind,
            target_count=todo.target_count,
            manual_count=todo.manual_count,
            done=todo.done,
            note=todo.note,
            position=todo.position,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def update(
        self, todo_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> DailyTodoEntity | None:
        row = await self.session.get(DailyTodo, todo_id)
        if not row or row.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    async def delete(self, todo_id: UUID, user_id: UUID) -> bool:
        row = await self.session.get(DailyTodo, todo_id)
        if not row or row.user_id != user_id:
            return False
        await self.session.delete(row)
        await self.session.flush()
        return True

    @staticmethod
    def _to_entity(row: DailyTodo) -> DailyTodoEntity:
        return DailyTodoEntity(
            id=row.id,
            user_id=row.user_id,
            todo_date=row.todo_date,
            title=row.title,
            kind=row.kind,
            target_count=row.target_count,
            manual_count=row.manual_count,
            done=row.done,
            note=row.note,
            position=row.position,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
