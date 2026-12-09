from datetime import date
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.application import Application, InterviewRound
from app.db.models.job import Job
from app.domain.entities.application import ApplicationEntity, InterviewRoundEntity


class ApplicationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_by_user(
        self,
        user_id: UUID,
        *,
        stage: str | None = None,
        keyword: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ApplicationEntity]:
        statement = select(Application).where(Application.user_id == user_id)
        if stage:
            statement = statement.where(Application.stage == stage)
        if keyword:
            statement = statement.join(Job, Job.id == Application.job_id).where(
                Job.title.ilike(f"%{keyword}%") | Job.company.ilike(f"%{keyword}%")
            )
        rows = await self.session.scalars(
            statement.order_by(Application.updated_at.desc()).limit(limit).offset(offset)
        )
        return [self._to_entity(row) for row in rows]

    async def count_by_user(
        self, user_id: UUID, *, stage: str | None = None, keyword: str | None = None
    ) -> int:
        statement = (
            select(func.count())
            .select_from(Application)
            .where(Application.user_id == user_id)
        )
        if stage:
            statement = statement.where(Application.stage == stage)
        if keyword:
            statement = statement.join(Job, Job.id == Application.job_id).where(
                Job.title.ilike(f"%{keyword}%") | Job.company.ilike(f"%{keyword}%")
            )
        return int(await self.session.scalar(statement) or 0)

    async def list_all_for_user(self, user_id: UUID) -> list[ApplicationEntity]:
        rows = await self.session.scalars(
            select(Application)
            .where(Application.user_id == user_id)
            .order_by(Application.created_at, Application.id)
        )
        return [self._to_entity(row) for row in rows]

    async def get_owned(
        self, application_id: UUID, user_id: UUID
    ) -> ApplicationEntity | None:
        row = await self.session.get(Application, application_id)
        if not row or row.user_id != user_id:
            return None
        return self._to_entity(row)

    async def exists_for_job(self, user_id: UUID, job_id: str) -> bool:
        row = await self.session.scalar(
            select(Application.id).where(
                Application.user_id == user_id,
                Application.job_id == job_id,
            )
        )
        return row is not None

    async def create(self, application: ApplicationEntity) -> ApplicationEntity:
        row = Application(
            id=application.id,
            user_id=application.user_id,
            job_id=application.job_id,
            stage=application.stage,
            viewed=application.viewed,
            note=application.note,
            next_action=application.next_action,
            when_text=application.when_text,
            next_interview_at=application.next_interview_at,
            next_interview_time=application.next_interview_time,
            position=application.position,
            resume_id=application.resume_id,
            draft_id=application.draft_id,
            name_style_id=application.name_style_id,
            resume_name_snapshot=application.resume_name_snapshot,
            draft_label_snapshot=application.draft_label_snapshot,
            file_name_snapshot=application.file_name_snapshot,
            applied_at=application.applied_at,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def update(
        self, application_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> ApplicationEntity | None:
        row = await self.session.get(Application, application_id)
        if not row or row.user_id != user_id:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    async def shift_positions(self, user_id: UUID, stage: str) -> None:
        await self.session.execute(
            update(Application)
            .where(Application.user_id == user_id, Application.stage == stage)
            .values(position=Application.position + 1)
        )

    async def update_positions(
        self, rows: list[tuple[UUID, str, int]]
    ) -> None:
        for application_id, stage, position in rows:
            await self.session.execute(
                update(Application)
                .where(Application.id == application_id)
                .values(stage=stage, position=position)
            )

    async def count_by_stage(self, user_id: UUID) -> dict[str, int]:
        rows = await self.session.execute(
            select(Application.stage, func.count())
            .where(Application.user_id == user_id)
            .group_by(Application.stage)
        )
        return {stage: int(count) for stage, count in rows}

    async def count_applied_on(self, user_id: UUID, applied_on: date) -> int:
        value = await self.session.scalar(
            select(func.count())
            .select_from(Application)
            .where(
                Application.user_id == user_id,
                Application.applied_at == applied_on,
            )
        )
        return int(value or 0)

    @staticmethod
    def _to_entity(row: Application) -> ApplicationEntity:
        return ApplicationEntity(
            id=row.id,
            user_id=row.user_id,
            job_id=row.job_id,
            stage=row.stage,
            viewed=row.viewed,
            note=row.note,
            next_action=row.next_action,
            when_text=row.when_text,
            next_interview_at=row.next_interview_at,
            next_interview_time=row.next_interview_time,
            position=row.position,
            resume_id=row.resume_id,
            draft_id=row.draft_id,
            name_style_id=row.name_style_id,
            resume_name_snapshot=row.resume_name_snapshot,
            draft_label_snapshot=row.draft_label_snapshot,
            file_name_snapshot=row.file_name_snapshot,
            applied_at=row.applied_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class InterviewRoundRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_by_application(self, application_id: UUID) -> list[InterviewRoundEntity]:
        rows = await self.session.scalars(
            select(InterviewRound)
            .where(InterviewRound.application_id == application_id)
            .order_by(InterviewRound.position, InterviewRound.created_at)
        )
        return [self._to_entity(row) for row in rows]

    async def list_for_applications(
        self, application_ids: list[UUID]
    ) -> dict[UUID, list[InterviewRoundEntity]]:
        if not application_ids:
            return {}
        rows = await self.session.scalars(
            select(InterviewRound)
            .where(InterviewRound.application_id.in_(application_ids))
            .order_by(InterviewRound.application_id, InterviewRound.position)
        )
        result: dict[UUID, list[InterviewRoundEntity]] = {}
        for row in rows:
            result.setdefault(row.application_id, []).append(self._to_entity(row))
        return result

    async def get_owned(
        self, round_id: UUID, user_id: UUID
    ) -> InterviewRoundEntity | None:
        row = await self.session.scalar(
            select(InterviewRound)
            .join(Application, Application.id == InterviewRound.application_id)
            .where(InterviewRound.id == round_id, Application.user_id == user_id)
        )
        return self._to_entity(row) if row else None

    async def count_by_application(self, application_id: UUID) -> int:
        rows = await self.session.scalars(
            select(InterviewRound.id).where(
                InterviewRound.application_id == application_id
            )
        )
        return len(list(rows))

    async def create(self, round_entity: InterviewRoundEntity) -> InterviewRoundEntity:
        row = InterviewRound(
            id=round_entity.id,
            application_id=round_entity.application_id,
            position=round_entity.position,
            name=round_entity.name,
            scheduled_date=round_entity.scheduled_date,
            scheduled_time=round_entity.scheduled_time,
            mode=round_entity.mode,
            interviewer=round_entity.interviewer,
            place=round_entity.place,
            note=round_entity.note,
            status=round_entity.status,
            result=round_entity.result,
            review_questions=round_entity.review_questions,
            review_answers=round_entity.review_answers,
            review_problems=round_entity.review_problems,
            review_gaps=round_entity.review_gaps,
            review_feedback=round_entity.review_feedback,
            review_prepare=round_entity.review_prepare,
        )
        self.session.add(row)
        await self.session.flush()
        return self._to_entity(row)

    async def update(
        self, round_id: UUID, user_id: UUID, values: dict[str, object]
    ) -> InterviewRoundEntity | None:
        row = await self.session.scalar(
            select(InterviewRound)
            .join(Application, Application.id == InterviewRound.application_id)
            .where(InterviewRound.id == round_id, Application.user_id == user_id)
        )
        if not row:
            return None
        for field, value in values.items():
            setattr(row, field, value)
        await self.session.flush()
        await self.session.refresh(row)
        return self._to_entity(row)

    async def delete(self, round_id: UUID, user_id: UUID) -> bool:
        row = await self.session.scalar(
            select(InterviewRound)
            .join(Application, Application.id == InterviewRound.application_id)
            .where(InterviewRound.id == round_id, Application.user_id == user_id)
        )
        if not row:
            return False
        await self.session.delete(row)
        await self.session.flush()
        return True

    async def update_positions(self, rows: list[tuple[UUID, int]]) -> None:
        for round_id, position in rows:
            await self.session.execute(
                update(InterviewRound)
                .where(InterviewRound.id == round_id)
                .values(position=position)
            )

    async def upcoming(
        self, user_id: UUID, from_date: date
    ) -> list[tuple[InterviewRoundEntity, ApplicationEntity]]:
        rows = await self.session.execute(
            select(InterviewRound, Application)
            .join(Application, Application.id == InterviewRound.application_id)
            .where(
                Application.user_id == user_id,
                InterviewRound.scheduled_date.is_not(None),
                InterviewRound.scheduled_date >= from_date,
                InterviewRound.status != "done",
            )
            .order_by(InterviewRound.scheduled_date, InterviewRound.scheduled_time)
        )
        return [
            (self._to_entity(round_row), ApplicationRepository._to_entity(application_row))
            for round_row, application_row in rows
        ]

    @staticmethod
    def _to_entity(row: InterviewRound) -> InterviewRoundEntity:
        return InterviewRoundEntity(
            id=row.id,
            application_id=row.application_id,
            position=row.position,
            name=row.name,
            scheduled_date=row.scheduled_date,
            scheduled_time=row.scheduled_time,
            mode=row.mode,
            interviewer=row.interviewer,
            place=row.place,
            note=row.note,
            status=row.status,
            result=row.result,
            review_questions=row.review_questions,
            review_answers=row.review_answers,
            review_problems=row.review_problems,
            review_gaps=row.review_gaps,
            review_feedback=row.review_feedback,
            review_prepare=row.review_prepare,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
