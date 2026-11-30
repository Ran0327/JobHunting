from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.ai import AiMessageAttachment
from app.db.models.file import File
from app.db.models.resume import ResumeDraft
from app.db.models.user import UserProfile
from app.domain.entities.file import FileEntity


class FileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, file: FileEntity) -> FileEntity:
        row = File(
            id=file.id,
            owner_user_id=file.owner_user_id,
            purpose=file.purpose,
            storage_backend=file.storage_backend,
            object_key=file.object_key,
            original_name=file.original_name,
            content_type=file.content_type,
            size_bytes=file.size_bytes,
            sha256=file.sha256,
            visibility=file.visibility,
            status=file.status,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def get_by_id(self, file_id: UUID) -> FileEntity | None:
        row = await self.session.get(File, file_id)
        return self._to_entity(row) if row else None

    async def get_owned(self, file_id: UUID, user_id: UUID) -> FileEntity | None:
        row = await self.session.get(File, file_id)
        if not row or row.owner_user_id != user_id:
            return None
        return self._to_entity(row)

    async def is_referenced(self, file_id: UUID) -> bool:
        profile_ref = await self.session.scalar(
            select(func.count())
            .select_from(UserProfile)
            .where(UserProfile.avatar_file_id == file_id)
        )
        if profile_ref:
            return True
        draft_ref = await self.session.scalar(
            select(func.count())
            .select_from(ResumeDraft)
            .where(ResumeDraft.document_file_id == file_id)
        )
        if draft_ref:
            return True
        attachment_ref = await self.session.scalar(
            select(func.count())
            .select_from(AiMessageAttachment)
            .where(AiMessageAttachment.file_id == file_id)
        )
        return bool(attachment_ref)

    async def mark_deleted(self, file_id: UUID) -> None:
        row = await self.session.get(File, file_id)
        if row:
            row.status = "deleted"
            row.deleted_at = datetime.now(UTC)

    @staticmethod
    def _to_entity(row: File) -> FileEntity:
        return FileEntity(
            id=row.id,
            owner_user_id=row.owner_user_id,
            purpose=row.purpose,
            storage_backend=row.storage_backend,
            object_key=row.object_key,
            original_name=row.original_name,
            content_type=row.content_type,
            size_bytes=row.size_bytes,
            sha256=row.sha256,
            visibility=row.visibility,
            status=row.status,
            created_at=row.created_at,
            deleted_at=row.deleted_at,
        )
