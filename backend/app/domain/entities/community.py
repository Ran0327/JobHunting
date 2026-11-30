from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class CommunityItemEntity:
    id: UUID
    user_id: UUID
    kind: str
    title: str
    category: str | None
    body: str | None
    excerpt: str | None
    snapshot_target: str | None
    snapshot_body: str | None
    resume_id: UUID | None
    resume_draft_id: UUID | None
    client_request_id: str | None
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None


@dataclass(slots=True)
class CommunityItemView:
    item: CommunityItemEntity
    author_name: str
    author_avatar_file_id: UUID | None
    like_count: int
    comment_count: int
    liked_by_me: bool
    saved_by_me: bool


@dataclass(slots=True)
class CommunityCommentEntity:
    id: UUID
    item_id: UUID
    user_id: UUID
    body: str
    created_at: datetime | None = None
    deleted_at: datetime | None = None


@dataclass(slots=True)
class CommunityCommentView:
    comment: CommunityCommentEntity
    author_name: str
    author_avatar_file_id: UUID | None
