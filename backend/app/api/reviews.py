from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db
from app.models.review import Review
from app.models.review_comment import ReviewComment

router = APIRouter()


@router.get("/reviews/{review_id}")
async def get_review(review_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Review)
        .where(Review.id == review_id)
        .options(selectinload(Review.comments))
    )
    review = result.scalar_one_or_none()
    if not review:
        return {"detail": "Review not found"}

    return {
        "id": str(review.id),
        "pull_request_id": str(review.pull_request_id),
        "commit_sha": review.commit_sha,
        "status": review.status,
        "trigger_type": review.trigger_type,
        "summary": review.summary,
        "blocked": review.blocked,
        "started_at": str(review.started_at),
        "completed_at": str(review.completed_at) if review.completed_at else None,
        "comments": [
            {
                "id": str(c.id),
                "review_id": str(c.review_id),
                "agent_name": c.agent_name,
                "severity": c.severity,
                "file_path": c.file_path,
                "line_start": c.line_start,
                "line_end": c.line_end,
                "title": c.title,
                "body": c.body,
                "suggestion_code": c.suggestion_code,
                "resolved": c.resolved,
            }
            for c in review.comments
        ],
    }
