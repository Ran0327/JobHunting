"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EMPTY_TEXT_ARRAY = sa.text("'{}'::text[]")
NOW = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="active", nullable=False),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint("status IN ('active', 'disabled')", name="ck_users_status"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("storage_backend", sa.String(length=16), server_default="local", nullable=False),
        sa.Column("object_key", sa.Text(), nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=True),
        sa.Column("content_type", sa.String(length=128), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=True),
        sa.Column("visibility", sa.String(length=16), server_default="private", nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "purpose IN ('avatar', 'resume_docx', 'resume_import', 'ai_image', 'ai_document')",
            name="ck_files_purpose",
        ),
        sa.CheckConstraint("visibility IN ('private', 'public')", name="ck_files_visibility"),
        sa.CheckConstraint("status IN ('pending', 'ready', 'deleted')", name="ck_files_status"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_backend", "object_key", name="uq_files_object"),
    )
    op.create_index("ix_files_owner_user_id", "files", ["owner_user_id"], unique=False)
    op.create_index(
        "ix_files_owner_purpose_created",
        "files",
        ["owner_user_id", "purpose", "created_at"],
        unique=False,
    )

    op.create_table(
        "jobs",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("company", sa.String(length=160), nullable=False),
        sa.Column("size", sa.String(length=80), server_default="", nullable=False),
        sa.Column("commute", sa.String(length=200), server_default="", nullable=False),
        sa.Column("family", sa.String(length=200), server_default="", nullable=False),
        sa.Column("salary", sa.String(length=120), server_default="", nullable=False),
        sa.Column("employment", sa.String(length=24), server_default="direct", nullable=False),
        sa.Column("recruit", sa.String(length=24), server_default="campus", nullable=False),
        sa.Column("tags", postgresql.ARRAY(sa.Text()), server_default=EMPTY_TEXT_ARRAY, nullable=False),
        sa.Column("reasons", postgresql.ARRAY(sa.Text()), server_default=EMPTY_TEXT_ARRAY, nullable=False),
        sa.Column("gaps", postgresql.ARRAY(sa.Text()), server_default=EMPTY_TEXT_ARRAY, nullable=False),
        sa.Column("duties", postgresql.ARRAY(sa.Text()), server_default=EMPTY_TEXT_ARRAY, nullable=False),
        sa.Column("aliases", postgresql.ARRAY(sa.Text()), server_default=EMPTY_TEXT_ARRAY, nullable=False),
        sa.Column("conditions", postgresql.ARRAY(sa.Text()), server_default=EMPTY_TEXT_ARRAY, nullable=False),
        sa.Column("negotiate", postgresql.ARRAY(sa.Text()), server_default=EMPTY_TEXT_ARRAY, nullable=False),
        sa.Column("rest", sa.Text(), server_default="", nullable=False),
        sa.Column("atmosphere", sa.Text(), server_default="", nullable=False),
        sa.Column("insider", sa.Text(), server_default="", nullable=False),
        sa.Column("channel", sa.Text(), server_default="", nullable=False),
        sa.Column("channel_ok", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("risk", sa.String(length=16), server_default="low", nullable=False),
        sa.Column("risk_text", sa.Text(), server_default="", nullable=False),
        sa.Column("extra", sa.Text(), server_default="", nullable=False),
        sa.Column("recommend", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "employment IN ('direct', 'outsourced', 'agency', 'internship', 'training')",
            name="ck_jobs_employment",
        ),
        sa.CheckConstraint("recruit IN ('campus', 'social', 'internship')", name="ck_jobs_recruit"),
        sa.CheckConstraint("risk IN ('low', 'medium', 'high')", name="ck_jobs_risk"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "job_salary_parts",
        sa.Column("job_id", sa.String(length=64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("job_id", "position"),
    )

    op.create_table(
        "job_favorites",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "job_id"),
    )

    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("target", sa.String(length=120), server_default="", nullable=False),
        sa.Column("blurb", sa.Text(), server_default="", nullable=False),
        sa.Column("summary", sa.Text(), server_default="", nullable=False),
        sa.Column("status", sa.String(length=16), server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint("status IN ('active', 'archived')", name="ck_resumes_status"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_resumes_user_updated", "resumes", ["user_id", "updated_at"], unique=False)

    op.create_table(
        "resume_drafts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resume_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.Column("summary", sa.Text(), server_default="", nullable=False),
        sa.Column("body_text", sa.Text(), nullable=True),
        sa.Column("document_file_id", sa.Uuid(), nullable=True),
        sa.Column("document_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source", sa.String(length=16), server_default="editor", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "source IN ('editor', 'import', 'generated')", name="ck_resume_drafts_source"
        ),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_file_id"], ["files.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_resume_drafts_resume_created",
        "resume_drafts",
        ["resume_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "resume_draft_sections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("draft_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.Column("title", sa.String(length=80), server_default="", nullable=False),
        sa.Column("before_text", sa.Text(), server_default="", nullable=False),
        sa.Column("after_text", sa.Text(), server_default="", nullable=False),
        sa.ForeignKeyConstraint(["draft_id"], ["resume_drafts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("draft_id", "position", name="uq_resume_sections_position"),
    )

    op.create_table(
        "resume_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resume_id", sa.Uuid(), nullable=False),
        sa.Column("task_key", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=200), server_default="", nullable=False),
        sa.Column("detail", sa.Text(), server_default="", nullable=False),
        sa.Column("done", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("resume_id", "task_key", name="uq_resume_tasks_key"),
    )

    op.create_table(
        "user_profiles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=80), server_default="", nullable=False),
        sa.Column("school", sa.String(length=160), server_default="", nullable=False),
        sa.Column("major", sa.String(length=160), server_default="", nullable=False),
        sa.Column("cohort", sa.String(length=32), server_default="", nullable=False),
        sa.Column("city", sa.String(length=64), server_default="", nullable=False),
        sa.Column("phone", sa.String(length=32), server_default="", nullable=False),
        sa.Column("contact_email", sa.String(length=320), server_default="", nullable=False),
        sa.Column("status_text", sa.String(length=200), server_default="", nullable=False),
        sa.Column("background", sa.Text(), server_default="", nullable=False),
        sa.Column("salary_expect", sa.String(length=120), server_default="", nullable=False),
        sa.Column("avatar_file_id", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["avatar_file_id"], ["files.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "user_directions",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("direction", sa.String(length=64), nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "direction"),
    )

    op.create_table(
        "user_preferences",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("current_resume_id", sa.Uuid(), nullable=True),
        sa.Column("current_draft_id", sa.Uuid(), nullable=True),
        sa.Column("name_style_id", sa.String(length=32), server_default="name-role", nullable=False),
        sa.Column("last_checklist_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["current_resume_id"], ["resumes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["current_draft_id"], ["resume_drafts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "applications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.String(length=64), nullable=False),
        sa.Column("stage", sa.String(length=16), server_default="applied", nullable=False),
        sa.Column("viewed", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("note", sa.Text(), server_default="", nullable=False),
        sa.Column("next_action", sa.Text(), server_default="", nullable=False),
        sa.Column("when_text", sa.String(length=64), server_default="", nullable=False),
        sa.Column("next_interview_at", sa.Date(), nullable=True),
        sa.Column("next_interview_time", sa.Time(), nullable=True),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.Column("resume_id", sa.Uuid(), nullable=True),
        sa.Column("draft_id", sa.Uuid(), nullable=True),
        sa.Column("name_style_id", sa.String(length=32), nullable=True),
        sa.Column("resume_name_snapshot", sa.String(length=120), nullable=True),
        sa.Column("draft_label_snapshot", sa.String(length=80), nullable=True),
        sa.Column("file_name_snapshot", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "stage IN ('applied', 'written_test', 'interview', 'offer', 'rejected')",
            name="ck_applications_stage",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"]),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["draft_id"], ["resume_drafts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "job_id", name="uq_applications_user_job"),
    )
    op.create_index(
        "ix_applications_user_stage_position",
        "applications",
        ["user_id", "stage", "position"],
        unique=False,
    )
    op.create_index(
        "ix_applications_user_updated", "applications", ["user_id", "updated_at"], unique=False
    )

    op.create_table(
        "interview_rounds",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.Column("name", sa.String(length=120), server_default="", nullable=False),
        sa.Column("scheduled_date", sa.Date(), nullable=True),
        sa.Column("scheduled_time", sa.Time(), nullable=True),
        sa.Column("mode", sa.String(length=16), nullable=True),
        sa.Column("interviewer", sa.String(length=120), server_default="", nullable=False),
        sa.Column("place", sa.String(length=200), server_default="", nullable=False),
        sa.Column("note", sa.Text(), server_default="", nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("result", sa.String(length=16), nullable=True),
        sa.Column("review_questions", sa.Text(), server_default="", nullable=False),
        sa.Column("review_answers", sa.Text(), server_default="", nullable=False),
        sa.Column("review_problems", sa.Text(), server_default="", nullable=False),
        sa.Column("review_gaps", sa.Text(), server_default="", nullable=False),
        sa.Column("review_feedback", sa.Text(), server_default="", nullable=False),
        sa.Column("review_prepare", sa.Text(), server_default="", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "mode IS NULL OR mode IN ('online', 'offline')",
            name="ck_interview_rounds_mode",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'scheduled', 'done')",
            name="ck_interview_rounds_status",
        ),
        sa.CheckConstraint(
            "result IS NULL OR result IN ('pending', 'passed', 'failed')",
            name="ck_interview_rounds_result",
        ),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_interview_rounds_application_position",
        "interview_rounds",
        ["application_id", "position"],
        unique=False,
    )

    op.create_table(
        "community_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=24), nullable=True),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("excerpt", sa.Text(), nullable=True),
        sa.Column("snapshot_target", sa.String(length=120), nullable=True),
        sa.Column("snapshot_body", sa.Text(), nullable=True),
        sa.Column("resume_id", sa.Uuid(), nullable=True),
        sa.Column("resume_draft_id", sa.Uuid(), nullable=True),
        sa.Column("client_request_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=16), server_default="published", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("kind IN ('resume_share', 'post')", name="ck_community_items_kind"),
        sa.CheckConstraint(
            "category IS NULL OR category IN ('experience', 'interview', 'qa', 'other')",
            name="ck_community_items_category",
        ),
        sa.CheckConstraint(
            "status IN ('published', 'hidden', 'deleted')",
            name="ck_community_items_status",
        ),
        sa.CheckConstraint(
            "(kind = 'post' AND body IS NOT NULL AND category IS NOT NULL) "
            "OR (kind = 'resume_share' AND excerpt IS NOT NULL AND snapshot_body IS NOT NULL)",
            name="ck_community_items_shape",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["resume_draft_id"], ["resume_drafts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_community_items_status_kind_created",
        "community_items",
        ["status", "kind", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_community_items_user_created",
        "community_items",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_index("ix_community_items_resume", "community_items", ["resume_id"], unique=False)
    op.create_index(
        "uq_community_items_client_request",
        "community_items",
        ["user_id", "client_request_id"],
        unique=True,
        postgresql_where=sa.text("client_request_id IS NOT NULL"),
    )

    op.create_table(
        "community_comments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["item_id"], ["community_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_community_comments_item_created",
        "community_comments",
        ["item_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "community_likes",
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(["item_id"], ["community_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("item_id", "user_id"),
    )

    op.create_table(
        "community_saves",
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(["item_id"], ["community_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("item_id", "user_id"),
    )

    op.create_table(
        "ai_threads",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=120), server_default="新对话", nullable=False),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ai_threads_user_last_message",
        "ai_threads",
        ["user_id", "last_message_at"],
        unique=False,
    )

    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("thread_id", sa.Uuid(), nullable=False),
        sa.Column("client_message_id", sa.String(length=64), nullable=True),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), server_default="", nullable=False),
        sa.Column("status", sa.String(length=16), server_default="complete", nullable=False),
        sa.Column("model", sa.String(length=64), nullable=True),
        sa.Column("prompt_tokens", sa.Integer(), nullable=True),
        sa.Column("completion_tokens", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("seq", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('user', 'assistant', 'system')", name="ck_ai_messages_role"),
        sa.CheckConstraint(
            "status IN ('streaming', 'complete', 'failed', 'aborted')",
            name="ck_ai_messages_status",
        ),
        sa.ForeignKeyConstraint(["thread_id"], ["ai_threads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("thread_id", "client_message_id", name="uq_ai_messages_client_id"),
    )
    op.create_index("ix_ai_messages_thread_seq", "ai_messages", ["thread_id", "seq"], unique=False)

    op.create_table(
        "ai_message_attachments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["message_id"], ["ai_messages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["file_id"], ["files.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("message_id", "position", name="uq_ai_attachments_position"),
    )


def downgrade() -> None:
    op.drop_table("ai_message_attachments")
    op.drop_index("ix_ai_messages_thread_seq", table_name="ai_messages")
    op.drop_table("ai_messages")
    op.drop_index("ix_ai_threads_user_last_message", table_name="ai_threads")
    op.drop_table("ai_threads")
    op.drop_table("community_saves")
    op.drop_table("community_likes")
    op.drop_index("ix_community_comments_item_created", table_name="community_comments")
    op.drop_table("community_comments")
    op.drop_index("uq_community_items_client_request", table_name="community_items")
    op.drop_index("ix_community_items_resume", table_name="community_items")
    op.drop_index("ix_community_items_user_created", table_name="community_items")
    op.drop_index("ix_community_items_status_kind_created", table_name="community_items")
    op.drop_table("community_items")
    op.drop_index(
        "ix_interview_rounds_application_position", table_name="interview_rounds"
    )
    op.drop_table("interview_rounds")
    op.drop_index("ix_applications_user_updated", table_name="applications")
    op.drop_index("ix_applications_user_stage_position", table_name="applications")
    op.drop_table("applications")
    op.drop_table("user_preferences")
    op.drop_table("user_directions")
    op.drop_table("user_profiles")
    op.drop_table("resume_tasks")
    op.drop_table("resume_draft_sections")
    op.drop_index("ix_resume_drafts_resume_created", table_name="resume_drafts")
    op.drop_table("resume_drafts")
    op.drop_index("ix_resumes_user_updated", table_name="resumes")
    op.drop_table("resumes")
    op.drop_table("job_favorites")
    op.drop_table("job_salary_parts")
    op.drop_table("jobs")
    op.drop_index("ix_files_owner_purpose_created", table_name="files")
    op.drop_index("ix_files_owner_user_id", table_name="files")
    op.drop_table("files")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
