from datetime import UTC, date, datetime, time
from uuid import UUID, uuid4

from app.core.errors import ConflictError
from app.db.uow import UnitOfWork
from app.domain.entities.ai import AiMessageEntity, AiThreadEntity
from app.domain.entities.application import ApplicationEntity, InterviewRoundEntity
from app.domain.entities.community import CommunityCommentEntity, CommunityItemEntity
from app.domain.entities.resume import (
    ResumeDraftEntity,
    ResumeEntity,
    ResumeSectionEntity,
    ResumeTaskEntity,
)
from app.domain.entities.user import PreferencesEntity, ProfileEntity
from app.schemas.legacy import LegacyImportResult, LegacySectionIn, LegacyStateIn
from app.services.file_service import FileServiceA

STAGE_MAP = {
    "已投递": "applied",
    "笔试": "written_test",
    "面试": "interview",
    "Offer": "offer",
    "未通过": "rejected",
}
CATEGORY_MAP = {
    "求职经验": "experience",
    "面试交流": "interview",
    "求职问答": "qa",
    "其他": "other",
}
ROUND_STATUS_MAP = {
    "待安排": "pending",
    "已安排": "scheduled",
    "已完成": "done",
}
ROUND_RESULT_MAP = {
    "待反馈": "pending",
    "通过": "passed",
    "未通过": "failed",
}
MODE_MAP = {"线上": "online", "线下": "offline"}


class LegacyImportServiceD:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def import_state(
        self, user_id: UUID, payload: LegacyStateIn
    ) -> LegacyImportResult:
        if await self.uow.legacy_imports.exists(user_id, payload.clientRequestId):
            raise ConflictError("这批本地数据已经导入过")

        result = LegacyImportResult()
        resume_entities: dict[str, ResumeEntity] = {}
        draft_entities: dict[str, ResumeDraftEntity] = {}
        draft_to_resume: dict[str, str] = {}
        resume_to_share: dict[str, UUID] = {}
        stage_positions: dict[str, int] = {}

        await self._import_profile(user_id, payload)
        await self._import_favorites(user_id, payload)

        for legacy_resume in payload.resumes:
            resume_id = uuid4()
            resume = await self.uow.resumes.create(
                ResumeEntity(
                    id=resume_id,
                    user_id=user_id,
                    name=legacy_resume.name,
                    target=legacy_resume.target or legacy_resume.name,
                    blurb=legacy_resume.blurb,
                    summary=legacy_resume.summary,
                    status="active",
                )
            )
            result.resumeIdMap[legacy_resume.id] = resume.id
            result.resumes += 1
            resume_entities[legacy_resume.id] = resume

            for position, task in enumerate(legacy_resume.tasks):
                await self.uow.resumes.create_task(
                    ResumeTaskEntity(
                        id=uuid4(),
                        resume_id=resume.id,
                        task_key=task.id,
                        title=task.title,
                        detail=task.detail,
                        done=task.done,
                        position=position,
                    )
                )

            drafts = legacy_resume.drafts
            if not drafts:
                drafts = []
            for legacy_draft in drafts:
                draft = await self._create_draft(
                    user_id,
                    resume,
                    legacy_draft.id,
                    legacy_draft.label,
                    legacy_draft.summary,
                    legacy_draft.body,
                    legacy_draft.sections,
                    legacy_draft.documentFileId,
                )
                result.draftIdMap[legacy_draft.id] = draft.id
                result.drafts += 1
                draft_entities[legacy_draft.id] = draft
                draft_to_resume[legacy_draft.id] = legacy_resume.id

            if not drafts:
                fallback_id = f"{legacy_resume.id}-v1"
                draft = await self._create_draft(
                    user_id,
                    resume,
                    fallback_id,
                    "版本一",
                    legacy_resume.summary,
                    None,
                    legacy_resume.sections,
                    None,
                )
                result.draftIdMap[fallback_id] = draft.id
                result.drafts += 1
                draft_entities[fallback_id] = draft
                draft_to_resume[fallback_id] = legacy_resume.id

        await self._import_preferences(user_id, payload, result)

        for legacy_application in payload.applications:
            job = await self.uow.jobs.get(legacy_application.jobId)
            if not job:
                continue
            if await self.uow.applications.exists_for_job(
                user_id, legacy_application.jobId
            ):
                continue
            stage = STAGE_MAP.get(legacy_application.stage, "applied")
            position = stage_positions.get(stage, 0)
            stage_positions[stage] = position + 1
            application_resume = resume_entities.get(
                legacy_application.resumeId or ""
            )
            application_draft = draft_entities.get(
                legacy_application.draftId or ""
            )
            application = await self.uow.applications.create(
                ApplicationEntity(
                    id=uuid4(),
                    user_id=user_id,
                    job_id=legacy_application.jobId,
                    stage=stage,
                    viewed=legacy_application.viewed,
                    note=legacy_application.note,
                    next_action=legacy_application.next,
                    when_text=legacy_application.when,
                    next_interview_at=None,
                    next_interview_time=None,
                    position=position,
                    resume_id=result.resumeIdMap.get(legacy_application.resumeId or ""),
                    draft_id=result.draftIdMap.get(legacy_application.draftId or ""),
                    name_style_id=legacy_application.nameStyleId,
                    resume_name_snapshot=(
                        application_resume.name if application_resume else None
                    ),
                    draft_label_snapshot=(
                        application_draft.label if application_draft else None
                    ),
                    file_name_snapshot=(
                        f"{application_resume.name} · {application_draft.label}.docx"
                        if application_resume and application_draft
                        else None
                    ),
                )
            )
            result.applicationIdMap[legacy_application.id] = application.id
            result.applications += 1
            next_date = None
            next_time = None
            for index, legacy_round in enumerate(legacy_application.rounds):
                scheduled_date = _parse_date(legacy_round.date)
                scheduled_time = _parse_time(legacy_round.time)
                if scheduled_date and next_date is None:
                    next_date = scheduled_date
                    next_time = scheduled_time
                await self.uow.rounds.create(
                    InterviewRoundEntity(
                        id=uuid4(),
                        application_id=application.id,
                        position=index,
                        name=legacy_round.name,
                        scheduled_date=scheduled_date,
                        scheduled_time=scheduled_time,
                        mode=MODE_MAP.get(legacy_round.mode),
                        interviewer=legacy_round.interviewer,
                        place=legacy_round.place,
                        note=legacy_round.note,
                        status=ROUND_STATUS_MAP.get(legacy_round.status, "pending"),
                        result=ROUND_RESULT_MAP.get(legacy_round.result),
                        review_questions=legacy_round.review.questions,
                        review_answers=legacy_round.review.answers,
                        review_problems=legacy_round.review.problems,
                        review_gaps=legacy_round.review.gaps,
                        review_feedback=legacy_round.review.feedback,
                        review_prepare=legacy_round.review.prepare,
                    )
                )
            if next_date:
                await self.uow.applications.update(
                    application.id,
                    user_id,
                    {
                        "next_interview_at": next_date,
                        "next_interview_time": next_time,
                    },
                )

        for legacy_share in payload.shares:
            share_draft = draft_entities.get(legacy_share.draftId or "")
            resume_legacy_id = (
                draft_to_resume.get(legacy_share.draftId or "")
                or legacy_share.resumeId
            )
            share_resume = resume_entities.get(resume_legacy_id or "")
            snapshot_body = (
                (share_draft.body_text if share_draft else None)
                or (legacy_share.excerpt or "")
            )
            item = await self.uow.community.create(
                CommunityItemEntity(
                    id=uuid4(),
                    user_id=user_id,
                    kind="resume_share",
                    title=legacy_share.title[:120] or "简历分享",
                    category=None,
                    body=None,
                    excerpt=(legacy_share.excerpt or snapshot_body)[:4000],
                    snapshot_target=share_resume.target if share_resume else None,
                    snapshot_body=snapshot_body[:20000] or "本地导入的简历分享",
                    resume_id=result.resumeIdMap.get(resume_legacy_id or ""),
                    resume_draft_id=result.draftIdMap.get(legacy_share.draftId or ""),
                    client_request_id=f"legacy-share-{legacy_share.id}"[:64],
                    status="published",
                )
            )
            result.itemIdMap[legacy_share.id] = item.id
            if resume_legacy_id:
                resume_to_share[resume_legacy_id] = item.id
            result.shares += 1

        for legacy_post in payload.posts:
            item = await self.uow.community.create(
                CommunityItemEntity(
                    id=uuid4(),
                    user_id=user_id,
                    kind="post",
                    title=legacy_post.title[:40] or "求职分享",
                    category=CATEGORY_MAP.get(legacy_post.category, "other"),
                    body=legacy_post.body[:2000] or "本地导入的帖子",
                    excerpt=None,
                    snapshot_target=None,
                    snapshot_body=None,
                    resume_id=None,
                    resume_draft_id=None,
                    client_request_id=f"legacy-post-{legacy_post.id}"[:64],
                    status="published",
                )
            )
            result.itemIdMap[legacy_post.id] = item.id
            result.posts += 1

        for legacy_comment in [*payload.shareComments, *payload.postComments]:
            item_id = result.itemIdMap.get(legacy_comment.postId)
            if not item_id or not legacy_comment.text.strip():
                continue
            await self.uow.community.create_comment(
                CommunityCommentEntity(
                    id=uuid4(),
                    item_id=item_id,
                    user_id=user_id,
                    body=legacy_comment.text.strip()[:2000],
                )
            )
            result.comments += 1

        for legacy_id in [*payload.shareLikes, *payload.postLikes]:
            item_id = self._resolve_item_id(legacy_id, result, resume_to_share)
            if item_id:
                await self.uow.community.add_like(item_id, user_id)
        for legacy_id in [*payload.shareSaves, *payload.postSaves]:
            item_id = self._resolve_item_id(legacy_id, result, resume_to_share)
            if item_id:
                await self.uow.community.add_save(item_id, user_id)

        for legacy_chat in payload.chats:
            thread_id = uuid4()
            await self.uow.ai_threads.create(
                AiThreadEntity(
                    id=thread_id,
                    user_id=user_id,
                    title=legacy_chat.title[:120] or "新对话",
                    last_message_at=datetime.now(UTC),
                )
            )
            result.chatIdMap[legacy_chat.id] = thread_id
            result.chats += 1
            for legacy_message in legacy_chat.messages:
                if legacy_message.role not in {"user", "assistant", "system"}:
                    continue
                await self.uow.ai_messages.create(
                    AiMessageEntity(
                        id=uuid4(),
                        thread_id=thread_id,
                        client_message_id=None,
                        role=legacy_message.role,
                        content=legacy_message.text,
                        status="complete",
                        model=None,
                        prompt_tokens=None,
                        completion_tokens=None,
                        error_code=None,
                        completed_at=datetime.now(UTC),
                    )
                )

        await self.uow.legacy_imports.create(
            user_id=user_id,
            client_request_id=payload.clientRequestId,
            source_version=str(payload.schemaVersion) if payload.schemaVersion else None,
        )
        await self.uow.commit()
        return result

    async def _import_profile(
        self, user_id: UUID, payload: LegacyStateIn
    ) -> None:
        profile_data = payload.profile
        values: dict[str, object] = {
            "name": profile_data.name,
            "school": profile_data.school,
            "major": profile_data.major,
            "cohort": profile_data.cohort,
            "city": profile_data.city,
            "phone": profile_data.phone,
            "contact_email": profile_data.email,
            "status_text": profile_data.status,
            "background": profile_data.background,
            "salary_expect": profile_data.salaryExpect,
        }
        if profile_data.avatarFileId:
            await FileServiceA(self.uow).validate_avatar(
                user_id, profile_data.avatarFileId
            )
            values["avatar_file_id"] = profile_data.avatarFileId
        profile = await self.uow.profiles.update(user_id, values)
        if not profile:
            profile = await self.uow.profiles.create(
                ProfileEntity(
                    user_id=user_id,
                    name=profile_data.name,
                    school=profile_data.school,
                    major=profile_data.major,
                    cohort=profile_data.cohort,
                    city=profile_data.city,
                    phone=profile_data.phone,
                    contact_email=profile_data.email,
                    status_text=profile_data.status,
                    background=profile_data.background,
                    salary_expect=profile_data.salaryExpect,
                    avatar_file_id=profile_data.avatarFileId,
                )
            )
        await self.uow.profiles.replace_directions(
            user_id, profile_data.directions
        )
        profile.directions = profile_data.directions

    async def _import_favorites(self, user_id: UUID, payload: LegacyStateIn) -> None:
        for job_id in payload.favorites:
            if await self.uow.jobs.get(job_id):
                await self.uow.favorites.add(user_id, job_id)

    async def _import_preferences(
        self, user_id: UUID, payload: LegacyStateIn, result: LegacyImportResult
    ) -> None:
        current_resume_id = result.resumeIdMap.get(payload.currentResumeId or "")
        current_draft_id = result.draftIdMap.get(payload.currentDraftId or "")
        last_checklist_at = (
            datetime.fromtimestamp(payload.lastChecklistAt / 1000, tz=UTC)
            if payload.lastChecklistAt
            else None
        )
        values: dict[str, object] = {
            "current_resume_id": current_resume_id,
            "current_draft_id": current_draft_id,
            "name_style_id": payload.nameStyleId or "name-role",
            "last_checklist_at": last_checklist_at,
        }
        preferences = await self.uow.preferences.update(user_id, values)
        if not preferences:
            await self.uow.preferences.create(
                PreferencesEntity(
                    user_id=user_id,
                    current_resume_id=current_resume_id,
                    current_draft_id=current_draft_id,
                    name_style_id=payload.nameStyleId or "name-role",
                    last_checklist_at=last_checklist_at,
                )
            )

    async def _create_draft(
        self,
        user_id: UUID,
        resume: ResumeEntity,
        legacy_id: str,
        label: str,
        summary: str,
        body: str | None,
        sections: list[LegacySectionIn],
        document_file_id: UUID | None,
    ) -> ResumeDraftEntity:
        if document_file_id:
            await FileServiceA(self.uow).validate_resume_document(
                user_id, document_file_id
            )
        return await self.uow.drafts.create(
            ResumeDraftEntity(
                id=uuid4(),
                resume_id=resume.id,
                label=label or "版本一",
                summary=summary,
                body_text=body,
                document_file_id=document_file_id,
                document_updated_at=datetime.now(UTC) if document_file_id else None,
                source="import",
                sections=[
                    ResumeSectionEntity(
                        title=section.title,
                        before_text=section.before,
                        after_text=section.after,
                        position=index,
                    )
                    for index, section in enumerate(sections)
                ],
            )
        )

    @staticmethod
    def _resolve_item_id(
        legacy_id: str,
        result: LegacyImportResult,
        resume_to_share: dict[str, UUID],
    ) -> UUID | None:
        if legacy_id.startswith("resume:"):
            return resume_to_share.get(legacy_id[7:])
        return result.itemIdMap.get(legacy_id)


def _parse_date(value: str) -> date | None:
    if not value:
        return None
    for pattern in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            continue
    return None


def _parse_time(value: str) -> time | None:
    if not value:
        return None
    for pattern in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(value, pattern).time()
        except ValueError:
            continue
    return None
