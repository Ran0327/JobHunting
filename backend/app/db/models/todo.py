from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DailyTodo(Base):
    __tablename__ = "daily_todos"
    __table_args__ = (
        CheckConstraint("kind IN ('manual', 'apply')", name="ck_daily_todos_kind"),
        CheckConstraint("target_count >= 0", name="ck_daily_todos_target_count"),
        CheckConstraint("manual_count >= 0", name="ck_daily_todos_manual_count"),
        Index("ix_daily_todos_user_date_position", "user_id", "todo_date", "position"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    todo_date: Mapped[date] = mapped_column(Date)
    title: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(16), default="manual")
    target_count: Mapped[int] = mapped_column(Integer, default=1)
    manual_count: Mapped[int] = mapped_column(Integer, default=0)
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[str] = mapped_column(Text, default="")
    position: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
