from datetime import datetime
from uuid import UUID, uuid4

import pytest

from app.core.errors import AppError, ForbiddenError
from app.domain.entities.community import (
    CommunityCommentEntity,
    CommunityCommentView,
    CommunityItemEntity,
    CommunityItemView,
)
from app.domain.entities.resume import ResumeDraftEntity, ResumeEntity
from app.domain.entities.user import ProfileEntity
from app.services.community_service import CommunityServiceA, ResumeShareServiceD


class FakeCommunityRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, CommunityItemEntity] = {}
        self.comments: dict[UUID, CommunityCommentEntity] = {}

    async def create(self, item):
        self.items[item.id] = item
        return item

    async def get(self, item_id):
        return self.items.get(item_id)

    async def get_by_client_request(self, user_id, client_request_id):
        return next(
            (
                item
                for item in self.items.values()
                if item.user_id == user_id
                and item.client_request_id == client_request_id
                and item.deleted_at is None
            ),
            None,
        )

    async def update(self, item_id, user_id, values):
        item = self.items.get(item_id)
        if not item or item.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(item, field, value)
        return item

    async def soft_delete(self, item_id, user_id):
        item = self.items.get(item_id)
        if not item or item.user_id != user_id:
            return False
        item.status = "deleted"
        item.deleted_at = datetime.now()
        return True

    async def list_feed(
        self,
        user_id,
        *,
        kind=None,
        category=None,
        mine=False,
        saved_by_user=None,
        page=1,
        page_size=20,
    ):
        items = [
            item
            for item in self.items.values()
            if item.status == "published" and item.deleted_at is None
        ]
        if kind:
            items = [item for item in items if item.kind == kind]
        if category:
            items = [item for item in items if item.category == category]
        if mine:
            items = [item for item in items if item.user_id == user_id]
        if saved_by_user:
            items = []
        return [self._view(item) for item in items], len(items)

    async def get_view(self, item_id, user_id):
        item = self.items.get(item_id)
        if not item or item.status != "published" or item.deleted_at is not None:
            return None
        return self._view(item)

    async def list_comments(self, item_id):
        return [
            CommunityCommentView(
                comment=comment,
                author_name="林晚宁",
                author_avatar_file_id=None,
            )
            for comment in self.comments.values()
            if comment.item_id == item_id and comment.deleted_at is None
        ]

    async def create_comment(self, comment):
        self.comments[comment.id] = comment
        return comment

    async def get_comment(self, comment_id):
        return self.comments.get(comment_id)

    async def soft_delete_comment(self, comment_id, user_id):
        comment = self.comments.get(comment_id)
        if not comment or comment.user_id != user_id:
            return False
        comment.deleted_at = datetime.now()
        return True

    async def add_like(self, item_id, user_id):
        pass

    async def remove_like(self, item_id, user_id):
        pass

    async def add_save(self, item_id, user_id):
        pass

    async def remove_save(self, item_id, user_id):
        pass

    @staticmethod
    def _view(item: CommunityItemEntity) -> CommunityItemView:
        return CommunityItemView(
            item=item,
            author_name="林晚宁",
            author_avatar_file_id=None,
            like_count=0,
            comment_count=0,
            liked_by_me=False,
            saved_by_me=False,
        )


class FakeResumeRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, ResumeEntity] = {}

    async def get_owned(self, resume_id, user_id):
        item = self.items.get(resume_id)
        return item if item and item.user_id == user_id else None


class FakeDraftRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, ResumeDraftEntity] = {}

    async def get_owned(self, draft_id, user_id):
        return self.items.get(draft_id)


class FakeProfileRepository:
    async def get_by_user_id(self, user_id):
        return ProfileEntity(user_id=user_id, name="林晚宁")


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.community = FakeCommunityRepository()
        self.resumes = FakeResumeRepository()
        self.drafts = FakeDraftRepository()
        self.profiles = FakeProfileRepository()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


def add_resume(uow: FakeUnitOfWork, user_id: UUID) -> tuple[UUID, UUID]:
    resume_id = uuid4()
    draft_id = uuid4()
    uow.resumes.items[resume_id] = ResumeEntity(
        id=resume_id,
        user_id=user_id,
        name="前端岗",
        target="前端 / Web 开发",
        blurb="",
        summary="",
        status="active",
    )
    uow.drafts.items[draft_id] = ResumeDraftEntity(
        id=draft_id,
        resume_id=resume_id,
        label="版本一",
        summary="",
        body_text="独立完成检索演示台，等待从 1.4 秒降到 0.5 秒。",
        document_file_id=None,
        source="editor",
        sections=[],
    )
    return resume_id, draft_id


@pytest.mark.asyncio
async def test_share_resume_builds_snapshot() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    resume_id, draft_id = add_resume(uow, user_id)

    view = await ResumeShareServiceD(uow).share(
        user_id,
        resume_id=resume_id,
        draft_id=draft_id,
        excerpt=None,
        client_request_id="req-1",
    )

    assert view.item.kind == "resume_share"
    assert view.item.snapshot_target == "前端 / Web 开发"
    assert "检索演示台" in (view.item.snapshot_body or "")
    assert uow.commits == 1


@pytest.mark.asyncio
async def test_share_is_idempotent_with_client_request_id() -> None:
    uow = FakeUnitOfWork()
    user_id = uuid4()
    resume_id, draft_id = add_resume(uow, user_id)
    service = ResumeShareServiceD(uow)

    first = await service.share(
        user_id,
        resume_id=resume_id,
        draft_id=draft_id,
        excerpt=None,
        client_request_id="req-1",
    )
    second = await service.share(
        user_id,
        resume_id=resume_id,
        draft_id=draft_id,
        excerpt=None,
        client_request_id="req-1",
    )

    assert first.item.id == second.item.id
    assert len(uow.community.items) == 1


@pytest.mark.asyncio
async def test_create_post_rejects_unknown_category() -> None:
    uow = FakeUnitOfWork()

    with pytest.raises(AppError):
        await CommunityServiceA(uow).create_post(
            uuid4(),
            title="标题",
            category="unknown",
            body="正文",
            client_request_id=None,
        )


@pytest.mark.asyncio
async def test_only_owner_can_delete_item() -> None:
    uow = FakeUnitOfWork()
    owner = uuid4()
    view = await CommunityServiceA(uow).create_post(
        owner,
        title="标题",
        category="experience",
        body="正文",
        client_request_id=None,
    )

    with pytest.raises(ForbiddenError):
        await CommunityServiceA(uow).delete(uuid4(), view.item.id)
