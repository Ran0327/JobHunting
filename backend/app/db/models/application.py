from datetime import date, datetime, time
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_applications_user_job"),
        CheckConstraint(
            "stage IN ('applied', 'written_test', 'interview', 'offer', 'rejected')",
            name="ck_applications_stage",
        ),
        Index("ix_applications_user_stage_position", "user_id", "stage", "position"),
        Index("ix_applications_user_updated", "user_id", "updated_at"),
        Index("ix_applications_user_applied_at", "user_id", "applied_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"))
    stage: Mapped[str] = mapped_column(String(16), default="applied")
    viewed: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[str] = mapped_column(Text, default="")
    next_action: Mapped[str] = mapped_column(Text, default="")
    when_text: Mapped[str] = mapped_column(String(64), default="")
    next_interview_at: Mapped[date | None] = mapped_column(Date)
    next_interview_time: Mapped[time | None] = mapped_column(Time)
    position: Mapped[int] = mapped_column(default=0)
    resume_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL")
    )
    draft_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("resume_drafts.id", ondelete="SET NULL")
    )
    name_style_id: Mapped[str | None] = mapped_column(String(32))
    resume_name_snapshot: Mapped[str | None] = mapped_column(String(120))
    draft_label_snapshot: Mapped[str | None] = mapped_column(String(80))
    file_name_snapshot: Mapped[str | None] = mapped_column(String(255))
    applied_at: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class InterviewRound(Base):
    __tablename__ = "interview_rounds"
    __table_args__ = (
        CheckConstraint(
            "mode IS NULL OR mode IN ('online', 'offline')",
            name="ck_interview_rounds_mode",
        ),
        CheckConstraint(
            "status IN ('pending', 'scheduled', 'done')",
            name="ck_interview_rounds_status",
        ),
        CheckConstraint(
            "result IS NULL OR result IN ('pending', 'passed', 'failed')",
            name="ck_interview_rounds_result",
        ),
        Index("ix_interview_rounds_application_position", "application_id", "position"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(default=0)
    name: Mapped[str] = mapped_column(String(120), default="")
    scheduled_date: Mapped[date | None] = mapped_column(Date)
    scheduled_time: Mapped[time | None] = mapped_column(Time)
    mode: Mapped[str | None] = mapped_column(String(16))
    interviewer: Mapped[str] = mapped_column(String(120), default="")
    place: Mapped[str] = mapped_column(String(200), default="")
    note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(16), default="pending")
    result: Mapped[str | None] = mapped_column(String(16))
    review_questions: Mapped[str] = mapped_column(Text, default="")
    review_answers: Mapped[str] = mapped_column(Text, default="")
    review_problems: Mapped[str] = mapped_column(Text, default="")
    review_gaps: Mapped[str] = mapped_column(Text, default="")
    review_feedback: Mapped[str] = mapped_column(Text, default="")
    review_prepare: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
