from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

EMPTY_TEXT_ARRAY = text("'{}'::text[]")


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint(
            "employment IN ('direct', 'outsourced', 'agency', 'internship', 'training')",
            name="ck_jobs_employment",
        ),
        CheckConstraint(
            "recruit IN ('campus', 'social', 'internship')", name="ck_jobs_recruit"
        ),
        CheckConstraint("risk IN ('low', 'medium', 'high')", name="ck_jobs_risk"),
        Index(
            "uq_jobs_source_external_id",
            "source",
            "external_id",
            unique=True,
            postgresql_where=text("external_id <> ''"),
        ),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    company: Mapped[str] = mapped_column(String(160))
    size: Mapped[str] = mapped_column(String(80), default="")
    commute: Mapped[str] = mapped_column(String(200), default="")
    family: Mapped[str] = mapped_column(String(200), default="")
    salary: Mapped[str] = mapped_column(String(120), default="")
    employment: Mapped[str] = mapped_column(String(24), default="direct")
    recruit: Mapped[str] = mapped_column(String(24), default="campus")
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(Text()), default=list, server_default=EMPTY_TEXT_ARRAY
    )
    reasons: Mapped[list[str]] = mapped_column(
        ARRAY(Text()), default=list, server_default=EMPTY_TEXT_ARRAY
    )
    gaps: Mapped[list[str]] = mapped_column(
        ARRAY(Text()), default=list, server_default=EMPTY_TEXT_ARRAY
    )
    duties: Mapped[list[str]] = mapped_column(
        ARRAY(Text()), default=list, server_default=EMPTY_TEXT_ARRAY
    )
    aliases: Mapped[list[str]] = mapped_column(
        ARRAY(Text()), default=list, server_default=EMPTY_TEXT_ARRAY
    )
    conditions: Mapped[list[str]] = mapped_column(
        ARRAY(Text()), default=list, server_default=EMPTY_TEXT_ARRAY
    )
    negotiate: Mapped[list[str]] = mapped_column(
        ARRAY(Text()), default=list, server_default=EMPTY_TEXT_ARRAY
    )
    rest: Mapped[str] = mapped_column(Text, default="")
    atmosphere: Mapped[str] = mapped_column(Text, default="")
    insider: Mapped[str] = mapped_column(Text, default="")
    channel: Mapped[str] = mapped_column(Text, default="")
    channel_ok: Mapped[bool] = mapped_column(Boolean, default=True)
    risk: Mapped[str] = mapped_column(String(16), default="low")
    risk_text: Mapped[str] = mapped_column(Text, default="")
    extra: Mapped[str] = mapped_column(Text, default="")
    recommend: Mapped[bool] = mapped_column(Boolean, default=False)
    source: Mapped[str] = mapped_column(
        String(24), default="manual", server_default=text("'manual'")
    )
    external_id: Mapped[str] = mapped_column(
        String(64), default="", server_default=text("''")
    )
    source_url: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    jd: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    raw_json: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb")
    )
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class JobSalaryPart(Base):
    __tablename__ = "job_salary_parts"

    job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(80))
    value: Mapped[str] = mapped_column(Text)


class JobFavorite(Base):
    __tablename__ = "job_favorites"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
