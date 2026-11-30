from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.entities.user import PreferencesEntity, ProfileEntity


class ProfileOut(BaseModel):
    name: str
    school: str
    major: str
    cohort: str
    city: str
    phone: str
    contactEmail: str
    statusText: str
    background: str
    salaryExpect: str
    avatarFileId: UUID | None
    directions: list[str]

    @classmethod
    def from_entity(cls, entity: ProfileEntity) -> "ProfileOut":
        return cls(
            name=entity.name,
            school=entity.school,
            major=entity.major,
            cohort=entity.cohort,
            city=entity.city,
            phone=entity.phone,
            contactEmail=entity.contact_email,
            statusText=entity.status_text,
            background=entity.background,
            salaryExpect=entity.salary_expect,
            avatarFileId=entity.avatar_file_id,
            directions=list(entity.directions or []),
        )


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=80)
    school: str | None = Field(default=None, max_length=160)
    major: str | None = Field(default=None, max_length=160)
    cohort: str | None = Field(default=None, max_length=32)
    city: str | None = Field(default=None, max_length=64)
    phone: str | None = Field(default=None, max_length=32)
    contactEmail: str | None = Field(default=None, max_length=320)
    statusText: str | None = Field(default=None, max_length=200)
    background: str | None = None
    salaryExpect: str | None = Field(default=None, max_length=120)
    avatarFileId: UUID | None = None
    directions: list[str] | None = None

    @field_validator("directions")
    @classmethod
    def clean_directions(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = [item.strip() for item in value if item.strip()]
        if len(cleaned) > 10:
            raise ValueError("求职方向最多 10 个")
        return list(dict.fromkeys(cleaned))


class PreferencesOut(BaseModel):
    currentResumeId: UUID | None
    currentDraftId: UUID | None
    nameStyleId: str
    lastChecklistAt: datetime | None

    @classmethod
    def from_entity(cls, entity: PreferencesEntity) -> "PreferencesOut":
        return cls(
            currentResumeId=entity.current_resume_id,
            currentDraftId=entity.current_draft_id,
            nameStyleId=entity.name_style_id,
            lastChecklistAt=entity.last_checklist_at,
        )


class PreferencesUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    currentResumeId: UUID | None = None
    currentDraftId: UUID | None = None
    nameStyleId: str | None = Field(default=None, max_length=32)
    lastChecklistAt: datetime | None = None
