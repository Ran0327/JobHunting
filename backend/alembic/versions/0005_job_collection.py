"""add job collection fields

Revision ID: 0005_job_collection
Revises: 0004_daily_todos
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005_job_collection"
down_revision: str | None = "0004_daily_todos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")


def upgrade() -> None:
    op.add_column(
        "jobs",
        sa.Column(
            "source",
            sa.String(length=24),
            server_default=sa.text("'manual'"),
            nullable=False,
        ),
    )
    op.add_column(
        "jobs",
        sa.Column(
            "external_id",
            sa.String(length=64),
            server_default=sa.text("''"),
            nullable=False,
        ),
    )
    op.add_column(
        "jobs",
        sa.Column(
            "source_url",
            sa.Text(),
            server_default=sa.text("''"),
            nullable=False,
        ),
    )
    op.add_column(
        "jobs",
        sa.Column("jd", sa.Text(), server_default=sa.text("''"), nullable=False),
    )
    op.add_column(
        "jobs",
        sa.Column(
            "raw_json",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "jobs",
        sa.Column(
            "first_seen_at",
            sa.DateTime(timezone=True),
            server_default=NOW,
            nullable=False,
        ),
    )
    op.add_column(
        "jobs",
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=NOW,
            nullable=False,
        ),
    )
    op.create_index(
        "uq_jobs_source_external_id",
        "jobs",
        ["source", "external_id"],
        unique=True,
        postgresql_where=sa.text("external_id <> ''"),
    )


def downgrade() -> None:
    op.drop_index("uq_jobs_source_external_id", table_name="jobs")
    op.drop_column("jobs", "last_seen_at")
    op.drop_column("jobs", "first_seen_at")
    op.drop_column("jobs", "raw_json")
    op.drop_column("jobs", "jd")
    op.drop_column("jobs", "source_url")
    op.drop_column("jobs", "external_id")
    op.drop_column("jobs", "source")
