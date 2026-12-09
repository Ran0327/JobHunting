from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.domain.entities.user import UserEntity
from app.schemas.interview import InterviewReviewOut, InterviewReviewRequest
from app.services.interview_service import InterviewServiceD

router = APIRouter(prefix="/interview", tags=["interview"])


@router.post("/review", response_model=InterviewReviewOut)
async def review_answer(
    payload: InterviewReviewRequest,
    _current_user: UserEntity = Depends(get_current_user),
) -> InterviewReviewOut:
    review = await InterviewServiceD().review(
        question=payload.question,
        kind=payload.kind,
        guide=payload.guide,
        direction=payload.direction,
        answer=payload.answer,
    )
    return InterviewReviewOut(review=review)
