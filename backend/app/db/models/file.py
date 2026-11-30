from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class File(Base):
    __tablename__ = "files"
    __table_args__ = (
        UniqueConstraint("storage_backend", "object_key", name="uq_files_object"),
        CheckConstraint(
            "purpose IN ('avatar', 'resume_docx', 'resume_import', 'ai_image', 'ai_document')",
            name="ck_files_purpose",
        ),
        CheckConstraint(
            "visibility IN ('private', 'public')", name="ck_files_visibility"
        ),
        CheckConstraint(
            "status IN ('pending', 'ready', 'deleted')", name="ck_files_status"
        ),
        Index("ix_files_owner_purpose_created", "owner_user_id", "purpose", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    purpose: Mapped[str] = mapped_column(String(32))
    storage_backend: Mapped[str] = mapped_column(String(16), default="local")
    object_key: Mapped[str] = mapped_column(Text)
    original_name: Mapped[str | None] = mapped_column(String(255))
    content_type: Mapped[str | None] = mapped_column(String(128))
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    sha256: Mapped[str | None] = mapped_column(String(64))
    visibility: Mapped[str] = mapped_column(String(16), default="private")
    status: Mapped[str] = mapped_column(String(16), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
