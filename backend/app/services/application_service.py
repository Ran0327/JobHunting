from dataclasses import dataclass, field
from datetime import date, time
from uuid import UUID, uuid4

from app.core.errors import AppError, ConflictError, NotFoundError
from app.db.uow import UnitOfWork
from app.domain.entities.application import (
    ApplicationEntity,
    InterviewRoundEntity,
)
from app.domain.entities.job import JobEntity

STAGES = ("applied", "written_test", "interview", "offer", "rejected")
STAGE_ORDER = {stage: index for index, stage in enumerate(STAGES)}
ROUND_STATUSES = {"pending", "scheduled", "done"}
ROUND_RESULTS = {"pending", "passed", "failed"}
ROUND_MODES = {"online", "offline"}


@dataclass(slots=True)
class ApplicationView:
    application: ApplicationEntity
    job: JobEntity | None
    rounds: list[InterviewRoundEntity] = field(default_factory=list)


@dataclass(slots=True)
class UpcomingInterview:
    application_id: UUID
    job: JobEntity | None
    round: InterviewRoundEntity


class ApplicationServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def list_applications(
        self,
        user_id: UUID,
        *,
        stage: str | None = None,
        keyword: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ApplicationView], int]:
        if stage and stage not in STAGE_ORDER:
            raise AppError("未知的投递阶段", code="INVALID_STAGE")
        offset = (page - 1) * page_size
        applications = await self.uow.applications.list_by_user(
            user_id,
            stage=stage,
            keyword=keyword,
            limit=page_size,
            offset=offset,
        )
        total = await self.uow.applications.count_by_user(
            user_id, stage=stage, keyword=keyword
        )
        return await self._build_views(applications), total

    async def get(self, user_id: UUID, application_id: UUID) -> ApplicationView:
        application = await self.uow.applications.get_owned(application_id, user_id)
        if not application:
            raise NotFoundError("投递记录不存在")
        rounds = await self.uow.rounds.list_by_application(application_id)
        job = await self.uow.jobs.get(application.job_id)
        return ApplicationView(application=application, job=job, rounds=rounds)

    async def create(
        self,
        user_id: UUID,
        *,
        job_id: str,
        resume_id: UUID | None,
        draft_id: UUID | None,
        name_style_id: str | None,
        note: str = "",
    ) -> ApplicationView:
        job = await self.uow.jobs.get(job_id)
        if not job:
            raise NotFoundError("职位不存在")
        if await self.uow.applications.exists_for_job(user_id, job_id):
            raise ConflictError("这个职位已经记过投递")

        resume = None
        draft = None
        if draft_id:
            draft = await self.uow.drafts.get_owned(draft_id, user_id)
            if not draft:
                raise NotFoundError("简历版本不存在")
            if resume_id and draft.resume_id != resume_id:
                raise AppError("简历和版本不匹配", code="RESUME_MISMATCH")
            resume_id = draft.resume_id
        if resume_id:
            resume = await self.uow.resumes.get_owned(resume_id, user_id)
            if not resume:
                raise NotFoundError("简历不存在")
            if draft is None:
                drafts = await self.uow.drafts.list_by_resume(resume_id)
                draft = drafts[0] if drafts else None

        file_name = None
        if resume and draft:
            file_name = f"{resume.name} · {draft.label}.docx"

        await self.uow.applications.shift_positions(user_id, "applied")
        application = ApplicationEntity(
            id=uuid4(),
            user_id=user_id,
            job_id=job_id,
            stage="applied",
            viewed=False,
            note=note,
            next_action="",
            when_text="刚刚确认",
            next_interview_at=None,
            next_interview_time=None,
            position=0,
            resume_id=resume_id,
            draft_id=draft.id if draft else None,
            name_style_id=name_style_id,
            resume_name_snapshot=resume.name if resume else None,
            draft_label_snapshot=draft.label if draft else None,
            file_name_snapshot=file_name,
            applied_at=date.today(),
        )
        created = await self.uow.applications.create(application)
        await self.uow.commit()
        return ApplicationView(application=created, job=job, rounds=[])

    async def update(
        self,
        user_id: UUID,
        application_id: UUID,
        *,
        note: str | None = None,
        next_action: str | None = None,
        when_text: str | None = None,
        viewed: bool | None = None,
    ) -> ApplicationView:
        values: dict[str, object] = {}
        if note is not None:
            values["note"] = note
        if next_action is not None:
            values["next_action"] = next_action
        if when_text is not None:
            values["when_text"] = when_text
        if viewed is not None:
            values["viewed"] = viewed
        updated = await self.uow.applications.update(
            application_id, user_id, values
        )
        if not updated:
            raise NotFoundError("投递记录不存在")
        await self.uow.commit()
        return await self.get(user_id, application_id)

    async def move(
        self, user_id: UUID, application_id: UUID, *, stage: str, position: int
    ) -> ApplicationView:
        if stage not in STAGE_ORDER:
            raise AppError("未知的投递阶段", code="INVALID_STAGE")
        applications = await self.uow.applications.list_all_for_user(user_id)
        target = next(
            (item for item in applications if item.id == application_id), None
        )
        if not target:
            raise NotFoundError("投递记录不存在")

        remaining = [item for item in applications if item.id != application_id]
        grouped: dict[str, list[ApplicationEntity]] = {name: [] for name in STAGES}
        for item in remaining:
            grouped.setdefault(item.stage, []).append(item)
        for items in grouped.values():
            items.sort(key=lambda item: (item.position, item.created_at or item.id.hex))

        target.stage = stage
        bucket = grouped.setdefault(stage, [])
        index = max(0, min(position, len(bucket)))
        bucket.insert(index, target)

        updates: list[tuple[UUID, str, int]] = []
        for stage_name, items in grouped.items():
            for index, item in enumerate(items):
                if (
                    item.id == application_id
                    or item.stage != stage_name
                    or item.position != index
                ):
                    updates.append((item.id, stage_name, index))
        await self.uow.applications.update_positions(updates)

        target_rounds = await self.uow.rounds.list_by_application(application_id)
        if stage == "interview" and not target_rounds:
            await self._create_first_round(application_id)

        await self.uow.commit()
        return await self.get(user_id, application_id)

    async def list_rounds(
        self, user_id: UUID, application_id: UUID
    ) -> list[InterviewRoundEntity]:
        if not await self.uow.applications.get_owned(application_id, user_id):
            raise NotFoundError("投递记录不存在")
        return await self.uow.rounds.list_by_application(application_id)

    async def create_round(
        self,
        user_id: UUID,
        application_id: UUID,
        *,
        name: str,
        scheduled_date: date | None,
        scheduled_time: time | None,
        mode: str | None,
        interviewer: str,
        place: str,
        note: str,
        status: str,
        result: str | None,
        review: dict[str, str],
    ) -> InterviewRoundEntity:
        if not await self.uow.applications.get_owned(application_id, user_id):
            raise NotFoundError("投递记录不存在")
        self._validate_round(status=status, result=result, mode=mode)
        position = await self.uow.rounds.count_by_application(application_id)
        round_entity = InterviewRoundEntity(
            id=uuid4(),
            application_id=application_id,
            position=position,
            name=name,
            scheduled_date=scheduled_date,
            scheduled_time=scheduled_time,
            mode=mode,
            interviewer=interviewer,
            place=place,
            note=note,
            status=status,
            result=result,
            review_questions=review.get("questions", ""),
            review_answers=review.get("answers", ""),
            review_problems=review.get("problems", ""),
            review_gaps=review.get("gaps", ""),
            review_feedback=review.get("feedback", ""),
            review_prepare=review.get("prepare", ""),
        )
        created = await self.uow.rounds.create(round_entity)
        await self._sync_next_interview(user_id, application_id)
        await self.uow.commit()
        return created

    async def update_round(
        self,
        user_id: UUID,
        application_id: UUID,
        round_id: UUID,
        *,
        values: dict[str, object],
    ) -> InterviewRoundEntity:
        if not await self.uow.applications.get_owned(application_id, user_id):
            raise NotFoundError("投递记录不存在")
        existing = await self.uow.rounds.get_owned(round_id, user_id)
        if not existing or existing.application_id != application_id:
            raise NotFoundError("面试轮次不存在")
        updated = await self.uow.rounds.update(round_id, user_id, values)
        if not updated:
            raise NotFoundError("面试轮次不存在")
        await self._sync_next_interview(user_id, application_id)
        await self.uow.commit()
        return updated

    async def delete_round(
        self, user_id: UUID, application_id: UUID, round_id: UUID
    ) -> None:
        if not await self.uow.applications.get_owned(application_id, user_id):
            raise NotFoundError("投递记录不存在")
        deleted = await self.uow.rounds.delete(round_id, user_id)
        if not deleted:
            raise NotFoundError("面试轮次不存在")
        rounds = await self.uow.rounds.list_by_application(application_id)
        await self.uow.rounds.update_positions(
            [(round_entity.id, index) for index, round_entity in enumerate(rounds)]
        )
        await self._sync_next_interview(user_id, application_id)
        await self.uow.commit()

    async def _build_views(
        self, applications: list[ApplicationEntity]
    ) -> list[ApplicationView]:
        ids = [application.id for application in applications]
        rounds = await self.uow.rounds.list_for_applications(ids)
        jobs = await self.uow.jobs.list_by_ids(
            list({application.job_id for application in applications})
        )
        jobs_by_id = {job.id: job for job in jobs}
        return [
            ApplicationView(
                application=application,
                job=jobs_by_id.get(application.job_id),
                rounds=rounds.get(application.id, []),
            )
            for application in applications
        ]

    async def _create_first_round(self, application_id: UUID) -> None:
        await self.uow.rounds.create(
            InterviewRoundEntity(
                id=uuid4(),
                application_id=application_id,
                position=0,
                name="第一轮面试",
                scheduled_date=None,
                scheduled_time=None,
                mode=None,
                interviewer="",
                place="",
                note="",
                status="pending",
                result=None,
                review_questions="",
                review_answers="",
                review_problems="",
                review_gaps="",
                review_feedback="",
                review_prepare="",
            )
        )

    @staticmethod
    def _validate_round(*, status: object, result: object, mode: object) -> None:
        if status is not None and status not in ROUND_STATUSES:
            raise AppError("未知的面试状态", code="INVALID_ROUND_STATUS")
        if result is not None and result not in ROUND_RESULTS:
            raise AppError("未知的面试结果", code="INVALID_ROUND_RESULT")
        if mode is not None and mode not in ROUND_MODES:
            raise AppError("未知的面试形式", code="INVALID_INTERVIEW_MODE")

    async def _sync_next_interview(
        self, user_id: UUID, application_id: UUID
    ) -> None:
        rounds = await self.uow.rounds.list_by_application(application_id)
        today = date.today()
        next_round = next(
            (
                round_entity
                for round_entity in rounds
                if round_entity.scheduled_date is not None
                and round_entity.scheduled_date >= today
                and round_entity.status != "done"
            ),
            None,
        )
        await self.uow.applications.update(
            application_id,
            user_id,
            {
                "next_interview_at": next_round.scheduled_date if next_round else None,
                "next_interview_time": (
                    next_round.scheduled_time if next_round else None
                ),
            },
        )


class ApplicationProgressServiceD:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def summary(
        self, user_id: UUID
    ) -> tuple[dict[str, int], int, int, list[UpcomingInterview]]:
        counts = await self.uow.applications.count_by_stage(user_id)
        total = sum(counts.values())
        offers = counts.get("offer", 0)
        upcoming = await self.upcoming(user_id)
        return counts, total, offers, upcoming

    async def upcoming(self, user_id: UUID) -> list[UpcomingInterview]:
        rows = await self.uow.rounds.upcoming(user_id, date.today())
        jobs = await self.uow.jobs.list_by_ids(
            list({application.job_id for _, application in rows})
        )
        jobs_by_id = {job.id: job for job in jobs}
        return [
            UpcomingInterview(
                application_id=application.id,
                job=jobs_by_id.get(application.job_id),
                round=round_entity,
            )
            for round_entity, application in rows
        ]
