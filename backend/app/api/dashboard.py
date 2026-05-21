from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.project import Project
from app.models.pull_request import PullRequest
from app.models.review import Review

router = APIRouter()


@router.get("/dashboard/overview")
async def dashboard_overview(db: AsyncSession = Depends(get_db)):
    total_projects = (await db.execute(select(func.count(Project.id)))).scalar() or 0
    total_prs = (await db.execute(select(func.count(PullRequest.id)))).scalar() or 0
    total_reviews = (await db.execute(select(func.count(Review.id)))).scalar() or 0
    active_blockers = (
        await db.execute(
            select(func.count(Review.id)).where(Review.blocked == True)
        )
    ).scalar() or 0

    return {
        "total_projects": total_projects,
        "total_prs": total_prs,
        "total_reviews": total_reviews,
        "active_blockers": active_blockers,
    }
