import json
import logging

from app.agents.base import AgentResult, BaseAgent
from app.agents.context import ReviewContext
from app.agents.prompts.architecture_prompts import ARCHITECTURE_SYSTEM_PROMPT, ARCHITECTURE_USER_PROMPT
from app.services.rag_service import RAGService
from app.config import settings

logger = logging.getLogger(__name__)


class ArchitectureConsistencyAgent(BaseAgent):
    def __init__(self, client, rag_service: RAGService, model: str = ""):
        super().__init__(client, model or settings.api_model)
        self.rag = rag_service

    @property
    def name(self) -> str:
        return "architecture_agent"

    async def analyze(self, context: ReviewContext) -> AgentResult:
        if "architecture" not in context.project_config.enabled_agents:
            return AgentResult(agent_name=self.name, comments=[], metadata={"skipped": True})

        files_diff = self._format_files_diff(context.files)

        # Query RAG for relevant architecture patterns
        rag_context = ""
        try:
            patterns = await self.rag.retrieve_patterns(
                str(context.project_id), files_diff[:2000], top_k=5
            )
            rag_context = "\n\n".join(
                f"[{p['metadata'].get('pattern_type', 'general')}] {p['content'][:500]}"
                for p in patterns
            ) if patterns else "No indexed patterns found. First contribution or project not indexed yet."
        except Exception:
            logger.exception("RAG retrieval failed")
            rag_context = "RAG retrieval unavailable."

        patterns_summary = self._summarize_files(context.files)

        system_prompt = ARCHITECTURE_SYSTEM_PROMPT.format(rag_context=rag_context)
        user_message = ARCHITECTURE_USER_PROMPT.format(
            title=context.title,
            patterns_summary=patterns_summary,
            files_diff=files_diff,
        )

        try:
            response = await self._call_llm(system_prompt, user_message, max_tokens=4096)
            findings = self._parse_response(response)
        except Exception:
            logger.exception("Architecture agent failed")
            findings = []

        return AgentResult(
            agent_name=self.name,
            comments=findings,
            metadata={"rag_results": len(rag_context) > 0},
        )

    def _format_files_diff(self, files) -> str:
        parts = []
        for f in files:
            if f.patch:
                patch = f.patch[:4000] + ("..." if len(f.patch) > 4000 else "")
                parts.append(f"\n### {f.file_path} ({f.language or 'text'})\n```\n{patch}\n```")
        return "\n".join(parts)

    def _summarize_files(self, files) -> str:
        """Create a brief summary of changed files for the prompt."""
        return ", ".join(
            f"{f.file_path} (+{f.additions}/-{f.deletions})"
            for f in files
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
            return data if isinstance(data, list) else data.get("findings", [])
        except (json.JSONDecodeError, ValueError):
            logger.warning("Could not parse architecture agent response")
            return []
