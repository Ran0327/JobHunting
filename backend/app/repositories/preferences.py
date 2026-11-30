from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import UserPreference
from app.domain.entities.user import PreferencesEntity


class PreferenceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> PreferencesEntity | None:
        row = await self.session.get(UserPreference, user_id)
        return self._to_entity(row) if row else None

    async def create(self, preferences: PreferencesEntity) -> PreferencesEntity:
        row = UserPreference(
            user_id=preferences.user_id,
            current_resume_id=preferences.current_resume_id,
            current_draft_id=preferences.current_draft_id,
            name_style_id=preferences.name_style_id,
            last_checklist_at=preferences.last_checklist_at,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def update(self, user_id: UUID, values: dict[str, object]) -> PreferencesEntity | None:
        row = await self.session.get(UserPreference, user_id)
        if not row:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    @staticmethod
    def _to_entity(row: UserPreference) -> PreferencesEntity:
        return PreferencesEntity(
            user_id=row.user_id,
            current_resume_id=row.current_resume_id,
            current_draft_id=row.current_draft_id,
            name_style_id=row.name_style_id,
            last_checklist_at=row.last_checklist_at,
            updated_at=row.updated_at,
        )
