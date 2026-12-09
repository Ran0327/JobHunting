"""add daily todos and application applied date

Revision ID: 0004_daily_todos
Revises: 0003_drop_legacy_imports
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_daily_todos"
down_revision: str | None = "0003_drop_legacy_imports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")


def upgrade() -> None:
    op.add_column("applications", sa.Column("applied_at", sa.Date(), nullable=True))
    op.create_index(
        "ix_applications_user_applied_at",
        "applications",
        ["user_id", "applied_at"],
        unique=False,
    )

    op.create_table(
        "daily_todos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("todo_date", sa.Date(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("kind", sa.String(length=16), server_default="manual", nullable=False),
        sa.Column("target_count", sa.Integer(), server_default="1", nullable=False),
        sa.Column("manual_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("done", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("note", sa.Text(), server_default="", nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=NOW,
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=NOW,
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('manual', 'apply')", name="ck_daily_todos_kind"
        ),
        sa.CheckConstraint(
            "target_count >= 0", name="ck_daily_todos_target_count"
        ),
        sa.CheckConstraint(
            "manual_count >= 0", name="ck_daily_todos_manual_count"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_daily_todos_user_date_position",
        "daily_todos",
        ["user_id", "todo_date", "position"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_daily_todos_user_date_position", table_name="daily_todos"
    )
    op.drop_table("daily_todos")
    op.drop_index(
        "ix_applications_user_applied_at", table_name="applications"
    )
    op.drop_column("applications", "applied_at")
