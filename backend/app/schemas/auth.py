from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain.entities.user import PreferencesEntity, ProfileEntity, UserEntity
from app.schemas.profile import PreferencesOut, ProfileOut


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("姓名不能为空")
        return cleaned


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: UUID
    email: EmailStr
    name: str
    avatarFileId: UUID | None

    @classmethod
    def from_entity(
        cls, user: UserEntity, profile: ProfileEntity | None
    ) -> "UserOut":
        return cls(
            id=user.id,
            email=user.email,
            name=profile.name if profile else "",
            avatarFileId=profile.avatar_file_id if profile else None,
        )


class MeOut(BaseModel):
    user: UserOut
    profile: ProfileOut
    preferences: PreferencesOut
    token: str | None = None

    @classmethod
    def from_entities(
        cls,
        user: UserEntity,
        profile: ProfileEntity,
        preferences: PreferencesEntity,
        token: str | None = None,
    ) -> "MeOut":
        return cls(
            user=UserOut.from_entity(user, profile),
            profile=ProfileOut.from_entity(profile),
            preferences=PreferencesOut.from_entity(preferences),
            token=token,
        )
