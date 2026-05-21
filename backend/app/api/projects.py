from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.project import Project

router = APIRouter()


@router.get("/projects")
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.active == True))
    projects = result.scalars().all()
    return {
        "projects": [
            {
                "id": str(p.id),
                "name": p.name,
                "platform": p.platform,
                "repo_url": p.repo_url,
                "config_path": p.config_path,
                "active": p.active,
                "created_at": str(p.created_at),
                "updated_at": str(p.updated_at),
            }
            for p in projects
        ]
    }


@router.get("/projects/{project_id}")
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        return {"detail": "Project not found"}
    return {
        "id": str(project.id),
        "name": project.name,
        "platform": project.platform,
        "repo_url": project.repo_url,
        "config_path": project.config_path,
        "active": project.active,
        "created_at": str(project.created_at),
        "updated_at": str(project.updated_at),
    }
