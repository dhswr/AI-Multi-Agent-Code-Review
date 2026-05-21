import json
import logging

from app.agents.base import AgentResult, BaseAgent
from app.agents.context import ReviewContext
from app.agents.prompts.risk_prompts import RISK_SYSTEM_PROMPT, RISK_USER_PROMPT
from app.services.pattern_matching import match_patterns

logger = logging.getLogger(__name__)


class RiskAssessmentAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "risk_assessment"

    async def analyze(self, context: ReviewContext) -> AgentResult:
        files_diff = self._format_files_diff(context.files)

        # Run regex-based pattern matching first (fast, no AI cost)
        regex_findings = []
        for f in context.files:
            if f.patch:
                regex_findings.extend(match_patterns(f.patch, f.file_path))

        # Build known patterns context from DB
        known_patterns = "No historical patterns recorded for this project yet."

        # Send to Claude for semantic analysis
        system_prompt = RISK_SYSTEM_PROMPT.format(known_patterns=known_patterns)
        user_message = RISK_USER_PROMPT.format(
            files_diff=files_diff,
            dependency_diff="No dependency changes detected.",
        )

        try:
            response = await self._call_llm(system_prompt, user_message, max_tokens=4096)
            ai_findings = self._parse_response(response)
        except Exception:
            logger.exception("Risk assessment agent failed")
            ai_findings = []

        # Merge regex and AI findings, deduplicate
        all_findings = self._deduplicate(regex_findings + ai_findings)

        return AgentResult(
            agent_name=self.name,
            comments=all_findings,
            metadata={
                "regex_findings": len(regex_findings),
                "ai_findings": len(ai_findings),
                "total_findings": len(all_findings),
            },
        )

    def _format_files_diff(self, files) -> str:
        parts = []
        for f in files:
            if f.patch:
                patch = f.patch[:3000] + ("..." if len(f.patch) > 3000 else "")
                parts.append(f"\n### {f.file_path}\n```\n{patch}\n```")
        return "\n".join(parts)

    def _deduplicate(self, findings: list[dict]) -> list[dict]:
        """Remove duplicate findings based on pattern_name + file_path + line."""
        seen = set()
        unique = []
        for f in findings:
            key = (f.get("pattern_name", ""), f.get("file_path", ""), f.get("line_start", 0))
            if key not in seen:
                seen.add(key)
                unique.append(f)
        return unique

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
            return data if isinstance(data, list) else data.get("findings", [])
        except (json.JSONDecodeError, ValueError):
            logger.warning("Could not parse risk assessment response")
            return []
