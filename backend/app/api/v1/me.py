from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_uow
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.profile import (
    PreferencesOut,
    PreferencesUpdate,
    ProfileOut,
    ProfileUpdate,
)
from app.services.profile_service import PreferenceServiceA, ProfileServiceA

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/profile", response_model=ProfileOut)
async def get_profile(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ProfileOut:
    profile = await ProfileServiceA(uow).get(current_user.id)
    return ProfileOut.from_entity(profile)


@router.patch("/profile", response_model=ProfileOut)
async def update_profile(
    payload: ProfileUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> ProfileOut:
    data = payload.model_dump(exclude_unset=True)
    values: dict[str, Any] = {}
    field_map = {
        "contactEmail": "contact_email",
        "statusText": "status_text",
        "salaryExpect": "salary_expect",
    }
    clear_avatar = False
    for key, value in data.items():
        if key == "avatarFileId":
            if value is None:
                clear_avatar = True
            else:
                values["avatar_file_id"] = value
        elif key != "directions":
            values[field_map.get(key, key)] = value
    profile = await ProfileServiceA(uow).update(
        current_user.id,
        name=values.get("name"),
        school=values.get("school"),
        major=values.get("major"),
        cohort=values.get("cohort"),
        city=values.get("city"),
        phone=values.get("phone"),
        contact_email=values.get("contact_email"),
        status_text=values.get("status_text"),
        background=values.get("background"),
        salary_expect=values.get("salary_expect"),
        avatar_file_id=values.get("avatar_file_id"),
        clear_avatar=clear_avatar,
        directions=data.get("directions"),
    )
    return ProfileOut.from_entity(profile)


@router.get("/preferences", response_model=PreferencesOut)
async def get_preferences(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> PreferencesOut:
    preferences = await PreferenceServiceA(uow).get(current_user.id)
    return PreferencesOut.from_entity(preferences)


@router.patch("/preferences", response_model=PreferencesOut)
async def update_preferences(
    payload: PreferencesUpdate,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> PreferencesOut:
    data = payload.model_dump(exclude_unset=True)
    preferences = await PreferenceServiceA(uow).update(
        current_user.id,
        current_resume_id=data.get("currentResumeId"),
        current_draft_id=data.get("currentDraftId"),
        name_style_id=data.get("nameStyleId"),
        last_checklist_at=data.get("lastChecklistAt"),
    )
    return PreferencesOut.from_entity(preferences)
