from pydantic import BaseModel, Field


class InterviewReviewRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    kind: str = Field(default="", max_length=32)
    guide: str = Field(default="", max_length=2000)
    direction: str = Field(default="", max_length=120)
    answer: str = Field(min_length=1, max_length=4000)


class InterviewReviewOut(BaseModel):
    review: str
