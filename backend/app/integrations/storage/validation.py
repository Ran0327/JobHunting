import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from app.core.errors import (
    AppError,
    FileTooLargeError,
    UnsupportedFileError,
)

DOCX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


@dataclass(frozen=True, slots=True)
class UploadPolicy:
    max_bytes: int
    visibility: str
    extensions: frozenset[str]


@dataclass(frozen=True, slots=True)
class ValidatedUpload:
    data: bytes
    content_type: str
    extension: str
    visibility: str
    original_name: str


POLICIES: dict[str, UploadPolicy] = {
    "avatar": UploadPolicy(
        max_bytes=2 * 1024 * 1024,
        visibility="public",
        extensions=frozenset({".jpg", ".jpeg", ".png", ".webp"}),
    ),
    "resume_docx": UploadPolicy(
        max_bytes=15 * 1024 * 1024,
        visibility="private",
        extensions=frozenset({".docx"}),
    ),
    "resume_import": UploadPolicy(
        max_bytes=15 * 1024 * 1024,
        visibility="private",
        extensions=frozenset({".docx"}),
    ),
    "ai_image": UploadPolicy(
        max_bytes=5 * 1024 * 1024,
        visibility="private",
        extensions=frozenset({".jpg", ".jpeg", ".png", ".webp"}),
    ),
    "ai_document": UploadPolicy(
        max_bytes=15 * 1024 * 1024,
        visibility="private",
        extensions=frozenset({".txt", ".md", ".pdf", ".docx"}),
    ),
}


def max_upload_bytes(purpose: str) -> int:
    policy = POLICIES.get(purpose)
    if not policy:
        raise AppError("不支持的文件用途", code="INVALID_FILE_PURPOSE")
    return policy.max_bytes


def validate_upload(purpose: str, filename: str, data: bytes) -> ValidatedUpload:
    policy = POLICIES.get(purpose)
    if not policy:
        raise AppError("不支持的文件用途", code="INVALID_FILE_PURPOSE")
    if len(data) > policy.max_bytes:
        raise FileTooLargeError("文件超过大小限制")
    if not data:
        raise AppError("文件不能为空", code="EMPTY_FILE")

    original_name = _clean_filename(filename)
    suffix = Path(original_name).suffix.lower()
    if suffix == ".jpeg":
        suffix = ".jpg"
    if suffix not in policy.extensions:
        raise UnsupportedFileError("文件类型不支持")

    content_type = _content_type_for(suffix, data)
    return ValidatedUpload(
        data=data,
        content_type=content_type,
        extension=suffix,
        visibility=policy.visibility,
        original_name=original_name,
    )


def _clean_filename(filename: str) -> str:
    name = Path(filename or "file").name
    cleaned = "".join(char for char in name if char.isprintable()).strip()
    return (cleaned or "file")[:255]


def _content_type_for(suffix: str, data: bytes) -> str:
    if suffix in {".jpg", ".jpeg"}:
        if not data.startswith(b"\xff\xd8\xff"):
            raise UnsupportedFileError("文件内容不是有效的 JPEG")
        return "image/jpeg"
    if suffix == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise UnsupportedFileError("文件内容不是有效的 PNG")
        return "image/png"
    if suffix == ".webp":
        if not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
            raise UnsupportedFileError("文件内容不是有效的 WebP")
        return "image/webp"
    if suffix == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise UnsupportedFileError("文件内容不是有效的 PDF")
        return "application/pdf"
    if suffix == ".docx":
        _validate_docx(data)
        return DOCX_CONTENT_TYPE
    if suffix in {".txt", ".md"}:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise UnsupportedFileError("文本文件必须使用 UTF-8 编码") from exc
        if "\x00" in text:
            raise UnsupportedFileError("文件内容不是有效的文本")
        return "text/markdown" if suffix == ".md" else "text/plain"
    raise UnsupportedFileError("文件类型不支持")


def _validate_docx(data: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
            if "word/document.xml" not in names or "[Content_Types].xml" not in names:
                raise UnsupportedFileError("文件内容不是有效的 Word 文档")
            if len(names) > 2000:
                raise UnsupportedFileError("Word 文档结构过于复杂")
            total = sum(info.file_size for info in archive.infolist())
            if total > 50 * 1024 * 1024:
                raise UnsupportedFileError("Word 文档解压后过大")
    except zipfile.BadZipFile as exc:
        raise UnsupportedFileError("文件内容不是有效的 Word 文档") from exc
