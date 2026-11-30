from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class UserEntity:
    id: UUID
    email: str
    password_hash: str
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    last_login_at: datetime | None = None


@dataclass(slots=True)
class ProfileEntity:
    user_id: UUID
    name: str = ""
    school: str = ""
    major: str = ""
    cohort: str = ""
    city: str = ""
    phone: str = ""
    contact_email: str = ""
    status_text: str = ""
    background: str = ""
    salary_expect: str = ""
    avatar_file_id: UUID | None = None
    directions: list[str] | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class PreferencesEntity:
    user_id: UUID
    current_resume_id: UUID | None = None
    current_draft_id: UUID | None = None
    name_style_id: str = "name-role"
    last_checklist_at: datetime | None = None
    updated_at: datetime | None = None
