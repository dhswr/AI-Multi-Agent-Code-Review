class AIReviewError(Exception):
    """Base exception for AI Code Review system."""


class WebhookValidationError(AIReviewError):
    """Webhook signature/token validation failed."""


class ProjectNotFoundError(AIReviewError):
    """Referenced project does not exist."""


class AgentExecutionError(AIReviewError):
    """An agent failed during analysis."""


class ConfigParseError(AIReviewError):
    """Failed to parse .ai-review.yml."""


class RAGIndexError(AIReviewError):
    """RAG indexing or retrieval failed."""


class GitServiceError(AIReviewError):
    """Git platform API interaction failed."""
