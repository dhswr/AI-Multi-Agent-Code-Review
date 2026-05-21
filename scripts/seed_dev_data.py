"""Seed the database with development data for testing the dashboard."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

# Ensure we use the same DB path as the backend (relative to backend dir)
os.chdir(os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.db.init_db import init_db
from app.db.session import async_session
from app.models.project import Project
from app.models.contributor import Contributor


async def seed():
    await init_db()

    project_id = uuid.uuid4()
    async with async_session() as session:
        project = Project(
            id=project_id,
            name="example-project",
            platform="github",
            repo_url="https://github.com/example/demo",
            webhook_secret="dev-secret",
            platform_token_enc="dev-token",
            active=True,
        )
        session.add(project)

        contributors = [
            Contributor(
                project_id=project_id,
                platform_user_id="1001",
                username="newbie-dev",
                trust_level="newcomer",
                total_prs=1,
                merged_prs=0,
                preferred_language="en",
            ),
            Contributor(
                project_id=project_id,
                platform_user_id="1002",
                username="regular-contributor",
                trust_level="active",
                total_prs=8,
                merged_prs=6,
                avg_review_rounds=1.5,
                preferred_language="zh",
            ),
            Contributor(
                project_id=project_id,
                platform_user_id="1003",
                username="core-maintainer",
                trust_level="core",
                total_prs=45,
                merged_prs=42,
                avg_review_rounds=0.8,
                preferred_language="en",
            ),
        ]
        session.add_all(contributors)
        await session.commit()
        print(f"Seeded project {project_id} with 3 contributors.")


if __name__ == "__main__":
    asyncio.run(seed())
