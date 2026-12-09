from dataclasses import dataclass, field
from datetime import date, datetime, time
from uuid import UUID


@dataclass(slots=True)
class InterviewRoundEntity:
    id: UUID
    application_id: UUID
    position: int
    name: str
    scheduled_date: date | None
    scheduled_time: time | None
    mode: str | None
    interviewer: str
    place: str
    note: str
    status: str
    result: str | None
    review_questions: str
    review_answers: str
    review_problems: str
    review_gaps: str
    review_feedback: str
    review_prepare: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class ApplicationEntity:
    id: UUID
    user_id: UUID
    job_id: str
    stage: str
    viewed: bool
    note: str
    next_action: str
    when_text: str
    next_interview_at: date | None
    next_interview_time: time | None
    position: int
    resume_id: UUID | None
    draft_id: UUID | None
    name_style_id: str | None
    resume_name_snapshot: str | None
    draft_label_snapshot: str | None
    file_name_snapshot: str | None
    applied_at: date | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    rounds: list[InterviewRoundEntity] = field(default_factory=list)
