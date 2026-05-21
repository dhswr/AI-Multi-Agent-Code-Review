import json
import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentResult, BaseAgent
from app.agents.context import ReviewContext
from app.models.contributor import Contributor
from app.models.pull_request import PullRequest
from app.config import settings

logger = logging.getLogger(__name__)


class ContributorProfiler(BaseAgent):
    def __init__(self, client, db: AsyncSession, model: str = ""):
        super().__init__(client, model or settings.api_model)
        self.db = db

    @property
    def name(self) -> str:
        return "contributor_profiler"

    async def analyze(self, context: ReviewContext) -> AgentResult:
        username = context.author.get("username", "")
        platform_id = context.author.get("platform_id", "")
        project_id = context.project_id

        # Query contributor stats from DB
        result = await self.db.execute(
            select(Contributor).where(
                Contributor.project_id == project_id,
                Contributor.platform_user_id == str(platform_id),
            )
        )
        contributor = result.scalar_one_or_none()

        if contributor:
            profile = {
                "username": contributor.username,
                "trust_level": contributor.trust_level,
                "total_prs": contributor.total_prs,
                "merged_prs": contributor.merged_prs,
                "avg_review_rounds": contributor.avg_review_rounds,
                "common_issues": contributor.common_issues or {},
                "preferred_language": contributor.preferred_language,
                "first_contribution": str(contributor.first_contribution_at) if contributor.first_contribution_at else None,
                "last_contribution": str(contributor.last_contribution_at) if contributor.last_contribution_at else None,
            }
        else:
            # New contributor — query cross-project history from the platform
            profile = self._compute_new_contributor_profile(username, platform_id)

        # Determine review depth based on trust level
        review_depth = self._get_review_depth(profile["trust_level"])

        return AgentResult(
            agent_name=self.name,
            comments=[],
            metadata={
                "trust_level": profile["trust_level"],
                "review_depth": review_depth,
                "total_prs": profile["total_prs"],
                "merged_prs": profile["merged_prs"],
                "merge_rate": (
                    round(profile["merged_prs"] / profile["total_prs"], 2)
                    if profile["total_prs"] > 0 else 0
                ),
                "common_issues": profile.get("common_issues", {}),
                "preferred_language": profile.get("preferred_language", "en"),
            },
        )

    def _compute_new_contributor_profile(self, username: str, platform_id: str) -> dict:
        """Generate a default profile for new/first-time contributors."""
        return {
            "username": username,
            "trust_level": "newcomer",
            "total_prs": 0,
            "merged_prs": 0,
            "avg_review_rounds": 0,
            "common_issues": {},
            "preferred_language": "en",
            "first_contribution": "new",
            "last_contribution": "new",
        }

    def _get_review_depth(self, trust_level: str) -> str:
        depth_map = {
            "newcomer": "deep",
            "active": "moderate",
            "core": "light",
        }
        return depth_map.get(trust_level, "moderate")
