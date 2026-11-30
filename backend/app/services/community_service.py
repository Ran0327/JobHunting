from uuid import UUID, uuid4

from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.community import (
    CommunityCommentEntity,
    CommunityCommentView,
    CommunityItemEntity,
    CommunityItemView,
)

KINDS = {"resume_share", "post"}
CATEGORIES = {"experience", "interview", "qa", "other"}


class ResumeShareServiceD:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def share(
        self,
        user_id: UUID,
        *,
        resume_id: UUID,
        draft_id: UUID,
        excerpt: str | None,
        client_request_id: str | None,
    ) -> CommunityItemView:
        if client_request_id:
            existing = await self.uow.community.get_by_client_request(
                user_id, client_request_id
            )
            if existing:
                view = await self.uow.community.get_view(existing.id, user_id)
                if view:
                    return view

        resume = await self.uow.resumes.get_owned(resume_id, user_id)
        if not resume:
            raise NotFoundError("简历不存在")
        draft = await self.uow.drafts.get_owned(draft_id, user_id)
        if not draft or draft.resume_id != resume_id:
            raise NotFoundError("简历版本不存在")

        snapshot_body = draft.body_text or "\n\n".join(
            f"{section.title}\n{section.after_text}" for section in draft.sections
        )
        snapshot_body = snapshot_body.strip()
        if not snapshot_body:
            raise AppError("简历内容为空，无法分享", code="EMPTY_RESUME")
        text = (excerpt or "").strip() or snapshot_body[:4000]

        item = await self.uow.community.create(
            CommunityItemEntity(
                id=uuid4(),
                user_id=user_id,
                kind="resume_share",
                title=resume.name,
                category=None,
                body=None,
                excerpt=text[:4000],
                snapshot_target=resume.target,
                snapshot_body=snapshot_body[:20000],
                resume_id=resume.id,
                resume_draft_id=draft.id,
                client_request_id=client_request_id,
                status="published",
            )
        )
        await self.uow.commit()
        view = await self.uow.community.get_view(item.id, user_id)
        if not view:
            raise NotFoundError("分享创建失败")
        return view


class CommunityServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def list_items(
        self,
        user_id: UUID,
        *,
        kind: str | None,
        category: str | None,
        mine: bool,
        page: int,
        page_size: int,
    ) -> tuple[list[CommunityItemView], int]:
        self._validate_kind(kind)
        self._validate_category(category)
        return await self.uow.community.list_feed(
            user_id,
            kind=kind,
            category=category,
            mine=mine,
            page=page,
            page_size=page_size,
        )

    async def list_saves(
        self, user_id: UUID, *, page: int, page_size: int
    ) -> tuple[list[CommunityItemView], int]:
        return await self.uow.community.list_feed(
            user_id,
            saved_by_user=user_id,
            page=page,
            page_size=page_size,
        )

    async def get(self, user_id: UUID, item_id: UUID) -> CommunityItemView:
        view = await self.uow.community.get_view(item_id, user_id)
        if not view:
            raise NotFoundError("内容不存在")
        return view

    async def create_post(
        self,
        user_id: UUID,
        *,
        title: str,
        category: str,
        body: str,
        client_request_id: str | None,
    ) -> CommunityItemView:
        self._validate_category(category)
        title = title.strip()
        body = body.strip()
        if not title or len(title) > 40:
            raise AppError("标题不能为空且不超过 40 个字", code="INVALID_TITLE")
        if not body or len(body) > 2000:
            raise AppError("正文不能为空且不超过 2000 个字", code="INVALID_BODY")
        if client_request_id:
            existing = await self.uow.community.get_by_client_request(
                user_id, client_request_id
            )
            if existing:
                view = await self.uow.community.get_view(existing.id, user_id)
                if view:
                    return view

        item = await self.uow.community.create(
            CommunityItemEntity(
                id=uuid4(),
                user_id=user_id,
                kind="post",
                title=title,
                category=category,
                body=body,
                excerpt=None,
                snapshot_target=None,
                snapshot_body=None,
                resume_id=None,
                resume_draft_id=None,
                client_request_id=client_request_id,
                status="published",
            )
        )
        await self.uow.commit()
        view = await self.uow.community.get_view(item.id, user_id)
        if not view:
            raise NotFoundError("帖子创建失败")
        return view

    async def update_post(
        self,
        user_id: UUID,
        item_id: UUID,
        *,
        title: str | None,
        category: str | None,
        body: str | None,
    ) -> CommunityItemView:
        item = await self.uow.community.get(item_id)
        if not item or item.status != "published":
            raise NotFoundError("内容不存在")
        if item.user_id != user_id:
            raise ForbiddenError("只能编辑自己的内容")
        if item.kind != "post":
            raise AppError("简历分享不能编辑", code="SHARE_IMMUTABLE")
        values: dict[str, object] = {}
        if title is not None:
            title = title.strip()
            if not title or len(title) > 40:
                raise AppError("标题不能为空且不超过 40 个字", code="INVALID_TITLE")
            values["title"] = title
        if category is not None:
            self._validate_category(category)
            values["category"] = category
        if body is not None:
            body = body.strip()
            if not body or len(body) > 2000:
                raise AppError("正文不能为空且不超过 2000 个字", code="INVALID_BODY")
            values["body"] = body
        updated = await self.uow.community.update(item_id, user_id, values)
        if not updated:
            raise NotFoundError("内容不存在")
        await self.uow.commit()
        view = await self.uow.community.get_view(item_id, user_id)
        if not view:
            raise NotFoundError("内容不存在")
        return view

    async def delete(self, user_id: UUID, item_id: UUID) -> None:
        item = await self.uow.community.get(item_id)
        if not item or item.status != "published":
            raise NotFoundError("内容不存在")
        if item.user_id != user_id:
            raise ForbiddenError("只能删除自己的内容")
        await self.uow.community.soft_delete(item_id, user_id)
        await self.uow.commit()

    async def list_comments(
        self, user_id: UUID, item_id: UUID
    ) -> list[CommunityCommentView]:
        await self.get(user_id, item_id)
        return await self.uow.community.list_comments(item_id)

    async def add_comment(
        self, user_id: UUID, item_id: UUID, text: str
    ) -> CommunityCommentView:
        await self.get(user_id, item_id)
        body = text.strip()
        if not body or len(body) > 2000:
            raise AppError("评论不能为空且不超过 2000 个字", code="INVALID_COMMENT")
        comment = await self.uow.community.create_comment(
            CommunityCommentEntity(
                id=uuid4(),
                item_id=item_id,
                user_id=user_id,
                body=body,
            )
        )
        profile = await self.uow.profiles.get_by_user_id(user_id)
        await self.uow.commit()
        return CommunityCommentView(
            comment=comment,
            author_name=profile.name if profile else "用户",
            author_avatar_file_id=profile.avatar_file_id if profile else None,
        )

    async def delete_comment(
        self, user_id: UUID, item_id: UUID, comment_id: UUID
    ) -> None:
        comment = await self.uow.community.get_comment(comment_id)
        if not comment or comment.item_id != item_id or comment.deleted_at:
            raise NotFoundError("评论不存在")
        if comment.user_id != user_id:
            raise ForbiddenError("只能删除自己的评论")
        await self.uow.community.soft_delete_comment(comment_id, user_id)
        await self.uow.commit()

    async def like(self, user_id: UUID, item_id: UUID) -> None:
        await self.get(user_id, item_id)
        await self.uow.community.add_like(item_id, user_id)
        await self.uow.commit()

    async def unlike(self, user_id: UUID, item_id: UUID) -> None:
        await self.get(user_id, item_id)
        await self.uow.community.remove_like(item_id, user_id)
        await self.uow.commit()

    async def save(self, user_id: UUID, item_id: UUID) -> None:
        await self.get(user_id, item_id)
        await self.uow.community.add_save(item_id, user_id)
        await self.uow.commit()

    async def unsave(self, user_id: UUID, item_id: UUID) -> None:
        await self.get(user_id, item_id)
        await self.uow.community.remove_save(item_id, user_id)
        await self.uow.commit()

    @staticmethod
    def _validate_kind(kind: str | None) -> None:
        if kind is not None and kind not in KINDS:
            raise AppError("未知的内容类型", code="INVALID_KIND")

    @staticmethod
    def _validate_category(category: str | None) -> None:
        if category is not None and category not in CATEGORIES:
            raise AppError("未知的帖子分类", code="INVALID_CATEGORY")
