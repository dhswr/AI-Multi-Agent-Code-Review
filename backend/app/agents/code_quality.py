import json
import logging

from app.agents.base import AgentResult, BaseAgent
from app.agents.context import ReviewContext
from app.agents.prompts.quality_prompts import QUALITY_SYSTEM_PROMPT, QUALITY_USER_PROMPT

logger = logging.getLogger(__name__)


class CodeQualityAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "code_quality"

    async def analyze(self, context: ReviewContext) -> AgentResult:
        review_depth = "moderate"
        trust_level = "active"
        if context.contributor_profile:
            review_depth = context.contributor_profile.get("review_depth", "moderate")
            trust_level = context.contributor_profile.get("trust_level", "active")

        # Apply depth-based filtering
        files_to_review = self._filter_by_depth(context.files, trust_level)

        if not files_to_review:
            return AgentResult(agent_name=self.name, comments=[], metadata={"files_reviewed": 0})

        # Determine focus areas based on project config
        focus_areas = "style, type safety, test coverage, documentation"
        if context.project_config.strict_mode:
            focus_areas = "all quality dimensions with maximum strictness"

        # Build file diff text
        files_diff = self._format_files_diff(files_to_review)

        # Detect project language
        languages = set(f.language for f in files_to_review if f.language)
        primary_language = languages.pop() if languages else "unknown"

        system_prompt = QUALITY_SYSTEM_PROMPT.format(
            review_depth=review_depth, focus_areas=focus_areas
        )
        user_message = QUALITY_USER_PROMPT.format(
            title=context.title,
            description=context.description,
            language=primary_language,
            files_diff=files_diff,
        )

        try:
            response = await self._call_llm(system_prompt, user_message, max_tokens=8192)
            findings = self._parse_response(response)
        except Exception:
            logger.exception("Code quality agent failed")
            findings = []

        return AgentResult(
            agent_name=self.name,
            comments=findings,
            metadata={"files_reviewed": len(files_to_review), "focus_areas": focus_areas},
        )

    def _filter_by_depth(self, files, trust_level: str):
        if trust_level == "core":
            # Only review new files or files with >50 lines changed
            return [
                f for f in files
                if f.change_type == "added" or (f.additions + f.deletions) > 50
            ]
        elif trust_level == "active":
            # Skip pure formatting changes
            return [f for f in files if f.change_type != "deleted"]
        else:
            return files

    def _format_files_diff(self, files) -> str:
        parts = []
        for f in files:
            parts.append(f"\n### {f.file_path} ({f.change_type}, +{f.additions}/-{f.deletions})")
            if f.patch:
                # Truncate very large patches
                patch = f.patch[:3000] + ("..." if len(f.patch) > 3000 else "")
                parts.append(f"```{f.language or ''}\n{patch}\n```")
        return "\n".join(parts)

    def _parse_response(self, response: str) -> list[dict]:
        """Parse Claude's JSON response into structured findings."""
        try:
            # Try direct JSON parse
            if "```json" in response:
                start = response.index("```json") + 7
                end = response.index("```", start)
                response = response[start:end]
            elif "```" in response:
                start = response.index("```") + 3
                end = response.index("```", start)
                response = response[start:end]

            data = json.loads(response.strip())
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and "findings" in data:
                return data["findings"]
            return []
        except (json.JSONDecodeError, ValueError):
            logger.warning("Could not parse agent response as JSON")
            return []
