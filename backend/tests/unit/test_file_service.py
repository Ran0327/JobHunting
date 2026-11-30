from uuid import UUID, uuid4

import pytest

from app.core.errors import ConflictError, NotFoundError
from app.domain.entities.file import FileEntity
from app.services import file_service


class FakeFileRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, FileEntity] = {}
        self.referenced: set[UUID] = set()

    async def create(self, file: FileEntity) -> FileEntity:
        self.items[file.id] = file
        return file

    async def get_by_id(self, file_id: UUID) -> FileEntity | None:
        return self.items.get(file_id)

    async def get_owned(self, file_id: UUID, user_id: UUID) -> FileEntity | None:
        file = self.items.get(file_id)
        return file if file and file.owner_user_id == user_id else None

    async def is_referenced(self, file_id: UUID) -> bool:
        return file_id in self.referenced

    async def mark_deleted(self, file_id: UUID) -> None:
        file = self.items.get(file_id)
        if file:
            file.status = "deleted"


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.files = FakeFileRepository()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakeStorage:
    def __init__(self) -> None:
        self.items: dict[str, bytes] = {}
        self.deleted: list[str] = []

    async def save(self, key: str, data: bytes) -> None:
        self.items[key] = data

    async def read(self, key: str) -> bytes:
        return self.items[key]

    async def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.items.pop(key, None)


@pytest.fixture
def storage(monkeypatch: pytest.MonkeyPatch) -> FakeStorage:
    fake = FakeStorage()
    monkeypatch.setattr(file_service, "get_storage", lambda: fake)
    return fake


@pytest.mark.asyncio
async def test_upload_and_read_avatar(
    storage: FakeStorage,
) -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    file = await file_service.FileServiceA(uow).upload(
        user_id=user_id,
        purpose="avatar",
        original_name="me.png",
        data=b"\x89PNG\r\n\x1a\n" + b"0" * 20,
    )

    assert file.visibility == "public"
    assert storage.items[file.object_key]
    read_file, data = await file_service.FileServiceA(uow).read_content(file.id, None)
    assert read_file.id == file.id
    assert data.startswith(b"\x89PNG")


@pytest.mark.asyncio
async def test_private_file_requires_owner(storage: FakeStorage) -> None:
    uow = FakeUnitOfWork()
    owner = uuid4()
    file = await file_service.FileServiceA(uow).upload(
        user_id=owner,
        purpose="resume_docx",
        original_name="resume.docx",
        data=_docx_bytes(),
    )

    with pytest.raises(NotFoundError):
        await file_service.FileServiceA(uow).read_content(file.id, uuid4())

    read_file, _ = await file_service.FileServiceA(uow).read_content(file.id, owner)
    assert read_file.id == file.id


@pytest.mark.asyncio
async def test_referenced_file_cannot_be_deleted(storage: FakeStorage) -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    file = await file_service.FileServiceA(uow).upload(
        user_id=user_id,
        purpose="avatar",
        original_name="me.png",
        data=b"\x89PNG\r\n\x1a\n" + b"0" * 20,
    )
    uow.files.referenced.add(file.id)

    with pytest.raises(ConflictError):
        await file_service.FileServiceA(uow).delete(user_id, file.id)


def _docx_bytes() -> bytes:
    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types />")
        archive.writestr("word/document.xml", "<w:document />")
    return buffer.getvalue()
