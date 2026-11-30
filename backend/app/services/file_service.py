import hashlib
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.file import FileEntity
from app.integrations.storage.factory import get_storage
from app.integrations.storage.validation import ValidatedUpload, validate_upload

settings = get_settings()


class FileServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def upload(
        self,
        *,
        user_id: UUID,
        purpose: str,
        original_name: str,
        data: bytes,
    ) -> FileEntity:
        validated = validate_upload(purpose, original_name, data)
        file_id = uuid4()
        object_key = self._object_key(user_id, purpose, file_id, validated)
        storage = get_storage()
        await storage.save(object_key, validated.data)

        entity = FileEntity(
            id=file_id,
            owner_user_id=user_id,
            purpose=purpose,
            storage_backend=settings.storage_backend,
            object_key=object_key,
            original_name=validated.original_name,
            content_type=validated.content_type,
            size_bytes=len(validated.data),
            sha256=hashlib.sha256(validated.data).hexdigest(),
            visibility=validated.visibility,
            status="ready",
        )
        try:
            created = await self.uow.files.create(entity)
            await self.uow.commit()
            return created
        except Exception:
            await storage.delete(object_key)
            raise

    async def get_metadata(self, user_id: UUID, file_id: UUID) -> FileEntity:
        file = await self.uow.files.get_owned(file_id, user_id)
        if not file or file.status != "ready":
            raise NotFoundError("文件不存在")
        return file

    async def read_content(
        self, file_id: UUID, requester_id: UUID | None
    ) -> tuple[FileEntity, bytes]:
        file = await self.uow.files.get_by_id(file_id)
        if not file or file.status != "ready":
            raise NotFoundError("文件不存在")
        if file.visibility != "public" and file.owner_user_id != requester_id:
            raise NotFoundError("文件不存在")
        data = await get_storage().read(file.object_key)
        return file, data

    async def download(self, user_id: UUID, file_id: UUID) -> tuple[FileEntity, bytes]:
        file = await self.uow.files.get_owned(file_id, user_id)
        if not file or file.status != "ready":
            raise NotFoundError("文件不存在")
        data = await get_storage().read(file.object_key)
        return file, data

    async def delete(self, user_id: UUID, file_id: UUID) -> None:
        file = await self.uow.files.get_owned(file_id, user_id)
        if not file or file.status != "ready":
            raise NotFoundError("文件不存在")
        if await self.uow.files.is_referenced(file_id):
            raise ConflictError("文件正在被使用，不能删除")
        await get_storage().delete(file.object_key)
        await self.uow.files.mark_deleted(file_id)
        await self.uow.commit()

    async def validate_avatar(self, user_id: UUID, file_id: UUID) -> FileEntity:
        file = await self.uow.files.get_owned(file_id, user_id)
        if not file or file.status != "ready" or file.purpose != "avatar":
            raise NotFoundError("头像文件不存在")
        return file

    async def validate_ai_attachment(
        self, user_id: UUID, file_id: UUID
    ) -> FileEntity:
        file = await self.uow.files.get_owned(file_id, user_id)
        if (
            not file
            or file.status != "ready"
            or file.purpose not in {"ai_image", "ai_document"}
        ):
            raise NotFoundError("?????")
        return file

    async def validate_resume_document(
        self, user_id: UUID, file_id: UUID
    ) -> FileEntity:
        file = await self.uow.files.get_owned(file_id, user_id)
        if (
            not file
            or file.status != "ready"
            or file.purpose not in {"resume_docx", "resume_import"}
        ):
            raise NotFoundError("简历文件不存在")
        return file

    @staticmethod
    def _object_key(
        user_id: UUID,
        purpose: str,
        file_id: UUID,
        upload: ValidatedUpload,
    ) -> str:
        now = datetime.now(UTC)
        return (
            f"u/{user_id}/{purpose}/{now.year}/{now.month:02d}/"
            f"{file_id}{upload.extension}"
        )
