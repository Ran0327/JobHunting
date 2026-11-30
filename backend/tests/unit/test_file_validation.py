import io
import zipfile

import pytest

from app.core.errors import FileTooLargeError, UnsupportedFileError
from app.integrations.storage.validation import validate_upload


def make_docx() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types />")
        archive.writestr("word/document.xml", "<w:document />")
    return buffer.getvalue()


def test_validate_avatar_png() -> None:
    result = validate_upload("avatar", "me.png", b"\x89PNG\r\n\x1a\n" + b"0" * 20)

    assert result.content_type == "image/png"
    assert result.visibility == "public"
    assert result.extension == ".png"


def test_validate_docx() -> None:
    result = validate_upload("resume_docx", "resume.docx", make_docx())

    assert result.content_type.endswith("wordprocessingml.document")
    assert result.visibility == "private"


def test_reject_wrong_magic_bytes() -> None:
    with pytest.raises(UnsupportedFileError):
        validate_upload("avatar", "fake.png", b"not a png")


def test_reject_invalid_docx() -> None:
    with pytest.raises(UnsupportedFileError):
        validate_upload("resume_docx", "resume.docx", b"not a zip")


def test_reject_oversized_avatar() -> None:
    with pytest.raises(FileTooLargeError):
        validate_upload("avatar", "big.png", b"\x89PNG\r\n\x1a\n" + b"0" * (3 * 1024 * 1024))
