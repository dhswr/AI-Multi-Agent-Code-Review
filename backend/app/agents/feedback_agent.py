import json
import logging

from app.agents.base import AgentResult, BaseAgent
from app.agents.context import ReviewContext
from app.agents.prompts.feedback_prompts import FEEDBACK_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class FriendlyFeedbackAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "feedback_agent"

    async def analyze(self, context: ReviewContext) -> AgentResult:
        trust_level = "active"
        preferred_language = "en"
        if context.contributor_profile:
            trust_level = context.contributor_profile.get("trust_level", "active")
            preferred_language = context.contributor_profile.get("preferred_language", "en")

        max_comments = context.project_config.max_comments_per_review

        # Collect all findings from Phase 2 agents
        all_findings = (
            context.quality_findings
            + context.architecture_findings
            + context.risk_findings
        )

        if not all_findings:
            return AgentResult(
                agent_name=self.name,
                comments=[],
                metadata={"summary": "No issues found. Code looks great!"},
            )

        # Delegate to Claude for tone rewriting, severity grading, deduplication
        system_prompt = FEEDBACK_SYSTEM_PROMPT.format(
            language=preferred_language,
            max_comments=max_comments,
            trust_level=trust_level,
        )

        raw_findings = json.dumps(all_findings, indent=2, ensure_ascii=False)
        user_message = f"""Synthesize the following code review findings into friendly, educational feedback.

PR Title: {context.title}
Contributor: {context.author.get('username', 'unknown')}

Raw findings from analysis agents:
{raw_findings}

Return a JSON array of final comments with: severity, title, body, suggestion_code, file_path.
Prioritize blockers first. Maximum {max_comments} comments."""

        try:
            response = await self._call_llm(system_prompt, user_message, max_tokens=8192)
            final_comments = self._parse_response(response)
        except Exception:
            logger.exception("Feedback agent failed")
            # Fallback: return raw findings
            final_comments = all_findings[:max_comments]

        # Sort by severity
        severity_order = {"blocker": 0, "warning": 1, "suggestion": 2}
        final_comments.sort(key=lambda c: severity_order.get(c.get("severity", "suggestion"), 2))

        return AgentResult(
            agent_name=self.name,
            comments=final_comments[:max_comments],
            metadata={
                "total_raw_findings": len(all_findings),
                "final_comment_count": min(len(final_comments), max_comments),
                "trust_level": trust_level,
            },
        )

    def _parse_response(self, response: str) -> list[dict]:
        try:
            if "```json" in response:
                start = response.index("```json") + 7
                end = response.index("```", start)
                response = response[start:end]
            elif "```" in response:
                start = response.index("```") + 3
                end = response.index("```", start)
                response = response[start:end]
            data = json.loads(response.strip())
            return data if isinstance(data, list) else data.get("comments", data.get("findings", []))
        except (json.JSONDecodeError, ValueError):
            logger.warning("Could not parse feedback agent response")
            return []
