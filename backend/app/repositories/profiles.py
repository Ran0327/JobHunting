from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import UserDirection, UserProfile
from app.domain.entities.user import ProfileEntity


class ProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> ProfileEntity | None:
        row = await self.session.get(UserProfile, user_id)
        if not row:
            return None
        directions = await self.list_directions(user_id)
        entity = self._to_entity(row)
        entity.directions = directions
        return entity

    async def create(self, profile: ProfileEntity) -> ProfileEntity:
        row = UserProfile(
            user_id=profile.user_id,
            name=profile.name,
            school=profile.school,
            major=profile.major,
            cohort=profile.cohort,
            city=profile.city,
            phone=profile.phone,
            contact_email=profile.contact_email,
            status_text=profile.status_text,
            background=profile.background,
            salary_expect=profile.salary_expect,
            avatar_file_id=profile.avatar_file_id,
        )
        self.session.add(row)
        await self.session.flush()
        entity = self._to_entity(row)
        entity.directions = []
        return entity

    async def update(self, user_id: UUID, values: dict[str, object]) -> ProfileEntity | None:
        row = await self.session.get(UserProfile, user_id)
        if not row:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        entity = self._to_entity(row)
        entity.directions = await self.list_directions(user_id)
        return entity

    async def list_directions(self, user_id: UUID) -> list[str]:
        rows = await self.session.scalars(
            select(UserDirection)
            .where(UserDirection.user_id == user_id)
            .order_by(UserDirection.position, UserDirection.direction)
        )
        return [row.direction for row in rows]

    async def replace_directions(self, user_id: UUID, directions: list[str]) -> None:
        await self.session.execute(delete(UserDirection).where(UserDirection.user_id == user_id))
        for position, direction in enumerate(directions):
            self.session.add(
                UserDirection(user_id=user_id, direction=direction, position=position)
            )
        await self.session.flush()

    @staticmethod
    def _to_entity(row: UserProfile) -> ProfileEntity:
        return ProfileEntity(
            user_id=row.user_id,
            name=row.name,
            school=row.school,
            major=row.major,
            cohort=row.cohort,
            city=row.city,
            phone=row.phone,
            contact_email=row.contact_email,
            status_text=row.status_text,
            background=row.background,
            salary_expect=row.salary_expect,
            avatar_file_id=row.avatar_file_id,
            updated_at=row.updated_at,
        )
