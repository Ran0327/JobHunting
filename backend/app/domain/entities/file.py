from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class FileEntity:
    id: UUID
    owner_user_id: UUID
    purpose: str
    storage_backend: str
    object_key: str
    original_name: str | None
    content_type: str | None
    size_bytes: int
    sha256: str | None
    visibility: str
    status: str
    created_at: datetime | None = None
    deleted_at: datetime | None = None
