import datetime as dt
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.entities.application import InterviewRoundEntity
from app.schemas.job import JobOut
from app.services.application_service import ApplicationView, UpcomingInterview


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    questions: str = ""
    answers: str = ""
    problems: str = ""
    gaps: str = ""
    feedback: str = ""
    prepare: str = ""


class ReviewOut(BaseModel):
    questions: str
    answers: str
    problems: str
    gaps: str
    feedback: str
    prepare: str

    @classmethod
    def from_entity(cls, entity: InterviewRoundEntity) -> "ReviewOut":
        return cls(
            questions=entity.review_questions,
            answers=entity.review_answers,
            problems=entity.review_problems,
            gaps=entity.review_gaps,
            feedback=entity.review_feedback,
            prepare=entity.review_prepare,
        )


class RoundIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(default="面试", max_length=120)
    date: dt.date | None = None
    time: dt.time | None = None
    mode: str | None = Field(default=None, max_length=16)
    interviewer: str = Field(default="", max_length=120)
    place: str = Field(default="", max_length=200)
    note: str = ""
    status: str = Field(default="pending", max_length=16)
    result: str | None = Field(default=None, max_length=16)
    review: ReviewIn = Field(default_factory=ReviewIn)


class RoundUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=120)
    position: int | None = Field(default=None, ge=0)
    date: dt.date | None = None
    time: dt.time | None = None
    mode: str | None = Field(default=None, max_length=16)
    interviewer: str | None = Field(default=None, max_length=120)
    place: str | None = Field(default=None, max_length=200)
    note: str | None = None
    status: str | None = Field(default=None, max_length=16)
    result: str | None = Field(default=None, max_length=16)
    review: ReviewIn | None = None


class RoundOut(BaseModel):
    id: UUID
    position: int
    name: str
    date: dt.date | None
    time: dt.time | None
    mode: str | None
    interviewer: str
    place: str
    note: str
    status: str
    result: str | None
    review: ReviewOut

    @classmethod
    def from_entity(cls, entity: InterviewRoundEntity) -> "RoundOut":
        return cls(
            id=entity.id,
            position=entity.position,
            name=entity.name,
            date=entity.scheduled_date,
            time=entity.scheduled_time,
            mode=entity.mode,
            interviewer=entity.interviewer,
            place=entity.place,
            note=entity.note,
            status=entity.status,
            result=entity.result,
            review=ReviewOut.from_entity(entity),
        )


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jobId: str = Field(min_length=1, max_length=64)
    resumeId: UUID | None = None
    draftId: UUID | None = None
    nameStyleId: str | None = Field(default=None, max_length=32)
    note: str = ""


class ApplicationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = None
    nextAction: str | None = None
    whenText: str | None = Field(default=None, max_length=64)
    viewed: bool | None = None


class MoveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stage: str
    position: int = Field(default=0, ge=0)


class ApplicationOut(BaseModel):
    id: UUID
    jobId: str
    job: JobOut | None
    stage: str
    viewed: bool
    note: str
    nextAction: str
    whenText: str
    nextInterviewAt: dt.date | None
    nextInterviewTime: dt.time | None
    position: int
    resumeId: UUID | None
    draftId: UUID | None
    nameStyleId: str | None
    resumeName: str | None
    draftLabel: str | None
    fileName: str | None
    appliedAt: dt.date | None
    createdAt: dt.datetime | None
    updatedAt: dt.datetime | None
    rounds: list[RoundOut]

    @classmethod
    def from_view(cls, view: ApplicationView) -> "ApplicationOut":
        app = view.application
        return cls(
            id=app.id,
            jobId=app.job_id,
            job=JobOut.from_entity(view.job) if view.job else None,
            stage=app.stage,
            viewed=app.viewed,
            note=app.note,
            nextAction=app.next_action,
            whenText=app.when_text,
            nextInterviewAt=app.next_interview_at,
            nextInterviewTime=app.next_interview_time,
            position=app.position,
            resumeId=app.resume_id,
            draftId=app.draft_id,
            nameStyleId=app.name_style_id,
            resumeName=app.resume_name_snapshot,
            draftLabel=app.draft_label_snapshot,
            fileName=app.file_name_snapshot,
            appliedAt=app.applied_at,
            createdAt=app.created_at,
            updatedAt=app.updated_at,
            rounds=[RoundOut.from_entity(item) for item in view.rounds],
        )


class ApplicationListOut(BaseModel):
    items: list[ApplicationOut]
    total: int
    page: int
    pageSize: int


class UpcomingOut(BaseModel):
    applicationId: UUID
    jobId: str | None
    company: str | None
    title: str | None
    roundName: str
    date: dt.date | None
    time: dt.time | None

    @classmethod
    def from_view(cls, item: UpcomingInterview) -> "UpcomingOut":
        return cls(
            applicationId=item.application_id,
            jobId=item.job.id if item.job else None,
            company=item.job.company if item.job else None,
            title=item.job.title if item.job else None,
            roundName=item.round.name,
            date=item.round.scheduled_date,
            time=item.round.scheduled_time,
        )


class ApplicationSummaryOut(BaseModel):
    total: int
    active: int
    offers: int
    counts: dict[str, int]
    upcomingInterviews: list[UpcomingOut]

