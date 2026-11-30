from datetime import datetime
from uuid import UUID

from app.core.errors import NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.user import PreferencesEntity, ProfileEntity
from app.services.file_service import FileServiceA


class ProfileServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def get(self, user_id: UUID) -> ProfileEntity:
        profile = await self.uow.profiles.get_by_user_id(user_id)
        if not profile:
            raise NotFoundError("个人资料不存在")
        return profile

    async def update(
        self,
        user_id: UUID,
        *,
        name: str | None = None,
        school: str | None = None,
        major: str | None = None,
        cohort: str | None = None,
        city: str | None = None,
        phone: str | None = None,
        contact_email: str | None = None,
        status_text: str | None = None,
        background: str | None = None,
        salary_expect: str | None = None,
        avatar_file_id: UUID | None = None,
        clear_avatar: bool = False,
        directions: list[str] | None = None,
    ) -> ProfileEntity:
        values: dict[str, object] = {}
        for field, value in (
            ("name", name),
            ("school", school),
            ("major", major),
            ("cohort", cohort),
            ("city", city),
            ("phone", phone),
            ("contact_email", contact_email),
            ("status_text", status_text),
            ("background", background),
            ("salary_expect", salary_expect),
        ):
            if value is not None:
                values[field] = value
        if clear_avatar:
            values["avatar_file_id"] = None
        elif avatar_file_id is not None:
            await FileServiceA(self.uow).validate_avatar(user_id, avatar_file_id)
            values["avatar_file_id"] = avatar_file_id

        profile = await self.uow.profiles.update(user_id, values)
        if not profile:
            raise NotFoundError("个人资料不存在")
        if directions is not None:
            await self.uow.profiles.replace_directions(user_id, directions)
            profile.directions = directions
        await self.uow.commit()
        return profile


class PreferenceServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def get(self, user_id: UUID) -> PreferencesEntity:
        preferences = await self.uow.preferences.get_by_user_id(user_id)
        if not preferences:
            raise NotFoundError("偏好设置不存在")
        return preferences

    async def update(
        self,
        user_id: UUID,
        *,
        current_resume_id: UUID | None = None,
        current_draft_id: UUID | None = None,
        name_style_id: str | None = None,
        last_checklist_at: datetime | None = None,
    ) -> PreferencesEntity:
        values: dict[str, object] = {}
        if current_resume_id is not None:
            values["current_resume_id"] = current_resume_id
        if current_draft_id is not None:
            values["current_draft_id"] = current_draft_id
        if name_style_id is not None:
            values["name_style_id"] = name_style_id
        if last_checklist_at is not None:
            values["last_checklist_at"] = last_checklist_at

        preferences = await self.uow.preferences.update(user_id, values)
        if not preferences:
            raise NotFoundError("偏好设置不存在")
        await self.uow.commit()
        return preferences
