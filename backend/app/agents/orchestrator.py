import asyncio
import logging
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import BaseAgent
from app.agents.context import ReviewContext

logger = logging.getLogger(__name__)


class ReviewOrchestrator:
    def __init__(self, agents: list[BaseAgent], db: AsyncSession):
        self.agents = {a.name: a for a in agents}
        self.db = db

    async def run_review(self, context: ReviewContext) -> dict[str, Any]:
        """
        Execute the 3-phase review pipeline:
        Phase 1: Contributor profiling
        Phase 2: Parallel analysis (quality, architecture, risk)
        Phase 3: Feedback synthesis
        """
        context.status = "in_progress"
        all_comments = []

        # Phase 1: Contributor profiling (sequential -- determines review depth)
        if "contributor_profiler" in self.agents:
            try:
                result = await self.agents["contributor_profiler"].analyze(context)
                context.contributor_profile = result.metadata
                logger.info(f"Profiler completed for {context.author.get('username')}")
            except Exception:
                logger.exception("Contributor profiler failed, using defaults")

        # Phase 2: Parallel analysis
        parallel_agents = [
            a for a in self.agents.values()
            if a.name in ("code_quality", "architecture_agent", "risk_assessment")
        ]
        if parallel_agents:
            results = await asyncio.gather(
                *[agent.analyze(context) for agent in parallel_agents],
                return_exceptions=True,
            )
            for result in results:
                if isinstance(result, Exception):
                    logger.error(f"Agent failed: {result}")
                    continue
                all_comments.extend(result.comments)
                setattr(context, f"{result.agent_name}_findings", result.comments)

        # Phase 3: Feedback synthesis
        if "feedback_agent" in self.agents:
            try:
                feedback_result = await self.agents["feedback_agent"].analyze(context)
                all_comments = feedback_result.comments
            except Exception:
                logger.exception("Feedback agent failed")

        context.final_feedback = all_comments
        context.status = "completed"

        return {
            "status": context.status,
            "comments": all_comments,
            "contributor_profile": context.contributor_profile,
        }
