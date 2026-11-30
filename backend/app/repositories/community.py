from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.community import (
    CommunityComment,
    CommunityItem,
    CommunityLike,
    CommunitySave,
)
from app.db.models.user import User, UserProfile
from app.domain.entities.community import (
    CommunityCommentEntity,
    CommunityCommentView,
    CommunityItemEntity,
    CommunityItemView,
)


class CommunityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, item: CommunityItemEntity) -> CommunityItemEntity:
        row = CommunityItem(
            id=item.id,
            user_id=item.user_id,
            kind=item.kind,
            title=item.title,
            category=item.category,
            body=item.body,
            excerpt=item.excerpt,
            snapshot_target=item.snapshot_target,
            snapshot_body=item.snapshot_body,
            resume_id=item.resume_id,
            resume_draft_id=item.resume_draft_id,
            client_request_id=item.client_request_id,
            status=item.status,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def get(self, item_id: UUID) -> CommunityItemEntity | None:
        row = await self.session.get(CommunityItem, item_id)
        return self._to_entity(row) if row else None

    async def get_by_client_request(
        self, user_id: UUID, client_request_id: str
    ) -> CommunityItemEntity | None:
        row = await self.session.scalar(
            select(CommunityItem).where(
                CommunityItem.user_id == user_id,
                CommunityItem.client_request_id == client_request_id,
                CommunityItem.deleted_at.is_(None),
            )
        )
        return self._to_entity(row) if row else None

    async def update(
        self, item_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> CommunityItemEntity | None:
        row = await self.session.get(CommunityItem, item_id)
        if not row or row.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    async def soft_delete(self, item_id: UUID, user_id: UUID) -> bool:
        row = await self.session.get(CommunityItem, item_id)
        if not row or row.user_id != user_id:
            return False
        row.status = "deleted"
        row.deleted_at = datetime.now(UTC)
        await self.session.flush()
        return True

    async def list_feed(
        self,
        user_id: UUID,
        *,
        kind: str | None = None,
        category: str | None = None,
        mine: bool = False,
        saved_by_user: UUID | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[CommunityItemView], int]:
        statement = self._feed_statement(user_id)
        count_statement = self._feed_count_statement()
        if kind:
            statement = statement.where(CommunityItem.kind == kind)
            count_statement = count_statement.where(CommunityItem.kind == kind)
        if category:
            statement = statement.where(CommunityItem.category == category)
            count_statement = count_statement.where(CommunityItem.category == category)
        if mine:
            statement = statement.where(CommunityItem.user_id == user_id)
            count_statement = count_statement.where(CommunityItem.user_id == user_id)
        if saved_by_user:
            statement = statement.join(
                CommunitySave, CommunitySave.item_id == CommunityItem.id
            ).where(CommunitySave.user_id == saved_by_user).order_by(
                CommunitySave.created_at.desc()
            )
            count_statement = count_statement.join(
                CommunitySave, CommunitySave.item_id == CommunityItem.id
            ).where(CommunitySave.user_id == saved_by_user)
        else:
            statement = statement.order_by(CommunityItem.created_at.desc())

        offset = (page - 1) * page_size
        rows = await self.session.execute(statement.limit(page_size).offset(offset))
        total = int(await self.session.scalar(count_statement) or 0)
        return [self._view_from_row(row) for row in rows], total

    async def get_view(
        self, item_id: UUID, user_id: UUID
    ) -> CommunityItemView | None:
        statement = self._feed_statement(user_id).where(CommunityItem.id == item_id)
        row = (await self.session.execute(statement)).first()
        return self._view_from_row(row) if row else None

    async def list_comments(self, item_id: UUID) -> list[CommunityCommentView]:
        rows = await self.session.execute(
            select(CommunityComment, UserProfile.name, UserProfile.avatar_file_id, User.email)
            .join(User, User.id == CommunityComment.user_id)
            .outerjoin(UserProfile, UserProfile.user_id == CommunityComment.user_id)
            .where(
                CommunityComment.item_id == item_id,
                CommunityComment.deleted_at.is_(None),
            )
            .order_by(CommunityComment.created_at)
        )
        return [self._comment_view_from_row(row) for row in rows]

    async def create_comment(
        self, comment: CommunityCommentEntity
    ) -> CommunityCommentEntity:
        row = CommunityComment(
            id=comment.id,
            item_id=comment.item_id,
            user_id=comment.user_id,
            body=comment.body,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_comment_entity(row)

    async def get_comment(self, comment_id: UUID) -> CommunityCommentEntity | None:
        row = await self.session.get(CommunityComment, comment_id)
        return self._to_comment_entity(row) if row else None

    async def soft_delete_comment(self, comment_id: UUID, user_id: UUID) -> bool:
        row = await self.session.get(CommunityComment, comment_id)
        if not row or row.user_id != user_id:
            return False
        row.deleted_at = datetime.now(UTC)
        await self.session.flush()
        return True

    async def add_like(self, item_id: UUID, user_id: UUID) -> None:
        row = await self.session.get(
            CommunityLike, {"item_id": item_id, "user_id": user_id}
        )
        if not row:
            self.session.add(CommunityLike(item_id=item_id, user_id=user_id))
            await self.session.flush()

    async def remove_like(self, item_id: UUID, user_id: UUID) -> None:
        await self.session.execute(
            delete(CommunityLike).where(
                CommunityLike.item_id == item_id,
                CommunityLike.user_id == user_id,
            )
        )

    async def add_save(self, item_id: UUID, user_id: UUID) -> None:
        row = await self.session.get(
            CommunitySave, {"item_id": item_id, "user_id": user_id}
        )
        if not row:
            self.session.add(CommunitySave(item_id=item_id, user_id=user_id))
            await self.session.flush()

    async def remove_save(self, item_id: UUID, user_id: UUID) -> None:
        await self.session.execute(
            delete(CommunitySave).where(
                CommunitySave.item_id == item_id,
                CommunitySave.user_id == user_id,
            )
        )

    def _feed_statement(self, user_id: UUID):
        like_count = (
            select(func.count())
            .select_from(CommunityLike)
            .where(CommunityLike.item_id == CommunityItem.id)
            .scalar_subquery()
        )
        comment_count = (
            select(func.count())
            .select_from(CommunityComment)
            .where(
                CommunityComment.item_id == CommunityItem.id,
                CommunityComment.deleted_at.is_(None),
            )
            .scalar_subquery()
        )
        liked_count = (
            select(func.count())
            .select_from(CommunityLike)
            .where(
                CommunityLike.item_id == CommunityItem.id,
                CommunityLike.user_id == user_id,
            )
            .scalar_subquery()
        )
        saved_count = (
            select(func.count())
            .select_from(CommunitySave)
            .where(
                CommunitySave.item_id == CommunityItem.id,
                CommunitySave.user_id == user_id,
            )
            .scalar_subquery()
        )
        return (
            select(
                CommunityItem,
                UserProfile.name,
                UserProfile.avatar_file_id,
                User.email,
                like_count.label("like_count"),
                comment_count.label("comment_count"),
                liked_count.label("liked_count"),
                saved_count.label("saved_count"),
            )
            .join(User, User.id == CommunityItem.user_id)
            .outerjoin(UserProfile, UserProfile.user_id == CommunityItem.user_id)
            .where(
                CommunityItem.status == "published",
                CommunityItem.deleted_at.is_(None),
            )
        )

    @staticmethod
    def _feed_count_statement():
        return (
            select(func.count())
            .select_from(CommunityItem)
            .where(
                CommunityItem.status == "published",
                CommunityItem.deleted_at.is_(None),
            )
        )

    @staticmethod
    def _view_from_row(row) -> CommunityItemView:
        item = CommunityRepository._to_entity(row[0])
        profile_name = row[1]
        avatar_file_id = row[2]
        email = row[3]
        author_name = profile_name or (email.split("@")[0] if email else "用户")
        return CommunityItemView(
            item=item,
            author_name=author_name,
            author_avatar_file_id=avatar_file_id,
            like_count=int(row[4] or 0),
            comment_count=int(row[5] or 0),
            liked_by_me=bool(row[6]),
            saved_by_me=bool(row[7]),
        )

    @staticmethod
    def _comment_view_from_row(row) -> CommunityCommentView:
        comment = CommunityRepository._to_comment_entity(row[0])
        profile_name = row[1]
        avatar_file_id = row[2]
        email = row[3]
        author_name = profile_name or (email.split("@")[0] if email else "用户")
        return CommunityCommentView(
            comment=comment,
            author_name=author_name,
            author_avatar_file_id=avatar_file_id,
        )

    @staticmethod
    def _to_entity(row: CommunityItem) -> CommunityItemEntity:
        return CommunityItemEntity(
            id=row.id,
            user_id=row.user_id,
            kind=row.kind,
            title=row.title,
            category=row.category,
            body=row.body,
            excerpt=row.excerpt,
            snapshot_target=row.snapshot_target,
            snapshot_body=row.snapshot_body,
            resume_id=row.resume_id,
            resume_draft_id=row.resume_draft_id,
            client_request_id=row.client_request_id,
            status=row.status,
            created_at=row.created_at,
            updated_at=row.updated_at,
            deleted_at=row.deleted_at,
        )

    @staticmethod
    def _to_comment_entity(row: CommunityComment) -> CommunityCommentEntity:
        return CommunityCommentEntity(
            id=row.id,
            item_id=row.item_id,
            user_id=row.user_id,
            body=row.body,
            created_at=row.created_at,
            deleted_at=row.deleted_at,
        )
