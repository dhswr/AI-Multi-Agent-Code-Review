from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from openai import AsyncOpenAI

from app.agents.context import ReviewContext
from app.config import settings


@dataclass
class AgentResult:
    agent_name: str
    comments: list[dict]
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseAgent(ABC):
    def __init__(self, client: AsyncOpenAI | None = None, model: str = ""):
        self.client = client or AsyncOpenAI(
            api_key=settings.api_key,
            base_url=settings.api_base_url,
        )
        self.model = model or settings.api_model

    @abstractmethod
    async def analyze(self, context: ReviewContext) -> AgentResult:
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    async def _call_llm(self, system_prompt: str, user_message: str, max_tokens: int = 4096) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        return response.choices[0].message.content or ""
