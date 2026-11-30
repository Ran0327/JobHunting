from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CommunityItem(Base):
    __tablename__ = "community_items"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('resume_share', 'post')", name="ck_community_items_kind"
        ),
        CheckConstraint(
            "category IS NULL OR category IN ('experience', 'interview', 'qa', 'other')",
            name="ck_community_items_category",
        ),
        CheckConstraint(
            "status IN ('published', 'hidden', 'deleted')",
            name="ck_community_items_status",
        ),
        CheckConstraint(
            "(kind = 'post' AND body IS NOT NULL AND category IS NOT NULL) "
            "OR (kind = 'resume_share' AND excerpt IS NOT NULL AND snapshot_body IS NOT NULL)",
            name="ck_community_items_shape",
        ),
        Index("ix_community_items_status_kind_created", "status", "kind", "created_at"),
        Index("ix_community_items_user_created", "user_id", "created_at"),
        Index("ix_community_items_resume", "resume_id"),
        Index(
            "uq_community_items_client_request",
            "user_id",
            "client_request_id",
            unique=True,
            postgresql_where=text("client_request_id IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(120))
    category: Mapped[str | None] = mapped_column(String(24))
    body: Mapped[str | None] = mapped_column(Text)
    excerpt: Mapped[str | None] = mapped_column(Text)
    snapshot_target: Mapped[str | None] = mapped_column(String(120))
    snapshot_body: Mapped[str | None] = mapped_column(Text)
    resume_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL")
    )
    resume_draft_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("resume_drafts.id", ondelete="SET NULL")
    )
    client_request_id: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default="published")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CommunityComment(Base):
    __tablename__ = "community_comments"
    __table_args__ = (Index("ix_community_comments_item_created", "item_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    item_id: Mapped[UUID] = mapped_column(
        ForeignKey("community_items.id", ondelete="CASCADE")
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CommunityLike(Base):
    __tablename__ = "community_likes"

    item_id: Mapped[UUID] = mapped_column(
        ForeignKey("community_items.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class CommunitySave(Base):
    __tablename__ = "community_saves"

    item_id: Mapped[UUID] = mapped_column(
        ForeignKey("community_items.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
