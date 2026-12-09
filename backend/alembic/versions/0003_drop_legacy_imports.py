"""drop legacy imports

Revision ID: 0003_drop_legacy_imports
Revises: 0002_legacy_imports
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_drop_legacy_imports"
down_revision: str | None = "0002_legacy_imports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index("ix_legacy_imports_user_id", table_name="legacy_imports")
    op.drop_table("legacy_imports")


def downgrade() -> None:
    op.create_table(
        "legacy_imports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("client_request_id", sa.String(length=64), nullable=False),
        sa.Column("source_version", sa.String(length=32), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "client_request_id", name="uq_legacy_imports_request"
        ),
    )
    op.create_index(
        "ix_legacy_imports_user_id", "legacy_imports", ["user_id"], unique=False
    )
