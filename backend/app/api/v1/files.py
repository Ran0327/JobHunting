from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status

from app.api.deps import (
    get_current_user,
    get_optional_current_user,
    get_uow,
)
from app.core.errors import FileTooLargeError, NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.file import FileEntity
from app.domain.entities.user import UserEntity
from app.integrations.storage.validation import max_upload_bytes
from app.schemas.file import FileOut
from app.services.file_service import FileServiceA

router = APIRouter(prefix="/files", tags=["files"])
CHUNK_SIZE = 1024 * 1024


@router.post("", response_model=FileOut, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    purpose: str = Form(...),
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> FileOut:
    data = await _read_limited(file, max_upload_bytes(purpose))
    entity = await FileServiceA(uow).upload(
        user_id=current_user.id,
        purpose=purpose,
        original_name=file.filename or "file",
        data=data,
    )
    return FileOut.from_entity(entity)


@router.get("/{file_id}", response_model=FileOut)
async def get_file(
    file_id: str,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> FileOut:
    file = await FileServiceA(uow).get_metadata(current_user.id, _uuid(file_id))
    return FileOut.from_entity(file)


@router.get("/{file_id}/content")
async def get_file_content(
    file_id: str,
    current_user: UserEntity | None = Depends(get_optional_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    file, data = await FileServiceA(uow).read_content(
        _uuid(file_id),
        current_user.id if current_user else None,
    )
    headers = _content_headers(file)
    headers["Content-Disposition"] = _content_disposition(file, inline=True)
    headers["Cache-Control"] = (
        "public, max-age=3600" if file.visibility == "public" else "private, no-store"
    )
    return Response(
        content=data,
        media_type=file.content_type or "application/octet-stream",
        headers=headers,
    )


@router.get("/{file_id}/download")
async def download_file(
    file_id: str,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    file, data = await FileServiceA(uow).download(current_user.id, _uuid(file_id))
    headers = _content_headers(file)
    headers["Content-Disposition"] = _content_disposition(file, inline=False)
    headers["Cache-Control"] = "private, no-store"
    return Response(
        content=data,
        media_type=file.content_type or "application/octet-stream",
        headers=headers,
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    file_id: str,
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> Response:
    await FileServiceA(uow).delete(current_user.id, _uuid(file_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def _read_limited(file: UploadFile, limit: int) -> bytes:
    data = bytearray()
    while chunk := await file.read(CHUNK_SIZE):
        data.extend(chunk)
        if len(data) > limit:
            raise FileTooLargeError("文件超过大小限制")
    return bytes(data)


def _uuid(value: str) -> UUID:
    try:
        return UUID(value)
    except ValueError as exc:
        raise NotFoundError("文件不存在") from exc


def _content_headers(file: FileEntity) -> dict[str, str]:
    return {
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox",
    }


def _content_disposition(file: FileEntity, *, inline: bool) -> str:
    name = quote(file.original_name or "file")
    mode = "inline" if inline else "attachment"
    return f"{mode}; filename*=UTF-8''{name}"
