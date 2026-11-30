from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.domain.entities.user import UserEntity


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> UserEntity | None:
        row = await self.session.scalar(select(User).where(User.email == email))
        return self._to_entity(row) if row else None

    async def get_by_id(self, user_id: UUID) -> UserEntity | None:
        row = await self.session.get(User, user_id)
        return self._to_entity(row) if row else None

    async def create(self, user: UserEntity) -> UserEntity:
        row = User(
            id=user.id,
            email=user.email,
            password_hash=user.password_hash,
            status=user.status,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def update_last_login(self, user_id: UUID, at: datetime) -> None:
        row = await self.session.get(User, user_id)
        if row:
            row.last_login_at = at

    @staticmethod
    def _to_entity(row: User) -> UserEntity:
        return UserEntity(
            id=row.id,
            email=row.email,
            password_hash=row.password_hash,
            status=row.status,
            created_at=row.created_at,
            updated_at=row.updated_at,
            last_login_at=row.last_login_at,
        )
