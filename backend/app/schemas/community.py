from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities.community import CommunityCommentView, CommunityItemView


class CommunityItemOut(BaseModel):
    id: UUID
    kind: str
    title: str
    category: str | None
    body: str | None
    excerpt: str | None
    snapshotTarget: str | None
    snapshotBody: str | None
    resumeId: UUID | None
    resumeDraftId: UUID | None
    authorName: str
    authorAvatarFileId: UUID | None
    likeCount: int
    commentCount: int
    likedByMe: bool
    savedByMe: bool
    createdAt: datetime | None
    updatedAt: datetime | None

    @classmethod
    def from_view(cls, view: CommunityItemView) -> "CommunityItemOut":
        item = view.item
        return cls(
            id=item.id,
            kind=item.kind,
            title=item.title,
            category=item.category,
            body=item.body,
            excerpt=item.excerpt,
            snapshotTarget=item.snapshot_target,
            snapshotBody=item.snapshot_body,
            resumeId=item.resume_id,
            resumeDraftId=item.resume_draft_id,
            authorName=view.author_name,
            authorAvatarFileId=view.author_avatar_file_id,
            likeCount=view.like_count,
            commentCount=view.comment_count,
            likedByMe=view.liked_by_me,
            savedByMe=view.saved_by_me,
            createdAt=item.created_at,
            updatedAt=item.updated_at,
        )


class CommunityListOut(BaseModel):
    items: list[CommunityItemOut]
    total: int
    page: int
    pageSize: int


class CommentOut(BaseModel):
    id: UUID
    body: str
    authorName: str
    authorAvatarFileId: UUID | None
    createdAt: datetime | None

    @classmethod
    def from_view(cls, view: CommunityCommentView) -> "CommentOut":
        return cls(
            id=view.comment.id,
            body=view.comment.body,
            authorName=view.author_name,
            authorAvatarFileId=view.author_avatar_file_id,
            createdAt=view.comment.created_at,
        )


class ShareCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resumeId: UUID
    draftId: UUID
    excerpt: str | None = Field(default=None, max_length=4000)
    clientRequestId: str | None = Field(default=None, max_length=64)


class PostCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=40)
    category: str
    body: str = Field(min_length=1, max_length=2000)
    clientRequestId: str | None = Field(default=None, max_length=64)


class PostUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=40)
    category: str | None = None
    body: str | None = Field(default=None, min_length=1, max_length=2000)


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=1, max_length=2000)
