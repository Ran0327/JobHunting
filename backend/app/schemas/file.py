from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.domain.entities.file import FileEntity


class FileOut(BaseModel):
    fileId: UUID
    purpose: str
    visibility: str
    originalName: str | None
    contentType: str | None
    sizeBytes: int
    createdAt: datetime | None

    @classmethod
    def from_entity(cls, entity: FileEntity) -> "FileOut":
        return cls(
            fileId=entity.id,
            purpose=entity.purpose,
            visibility=entity.visibility,
            originalName=entity.original_name,
            contentType=entity.content_type,
            sizeBytes=entity.size_bytes,
            createdAt=entity.created_at,
        )
