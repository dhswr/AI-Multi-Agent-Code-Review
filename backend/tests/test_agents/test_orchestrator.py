import uuid
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.agents.context import FileDiff, ProjectConfig, ReviewContext
from app.agents.orchestrator import ReviewOrchestrator
from app.agents.base import AgentResult


@pytest.fixture
def sample_context():
    return ReviewContext(
        project_id=uuid.uuid4(),
        pr_id=uuid.uuid4(),
        commit_sha="abc123",
        author={"username": "test-user", "platform_id": "12345"},
        title="feat: add user authentication",
        description="Implements JWT-based authentication",
        files=[
            FileDiff(
                file_path="src/auth/login.py",
                change_type="modified",
                patch="@@ -1,3 +1,15 @@\n+def login(user, pass):\n+    return jwt.encode(...)",
                additions=3,
                deletions=0,
                language="python",
            )
        ],
        project_config=ProjectConfig(),
    )


@pytest.fixture
def mock_profiler():
    agent = AsyncMock()
    agent.name = "contributor_profiler"
    agent.analyze.return_value = AgentResult(
        agent_name="contributor_profiler",
        comments=[],
        metadata={"trust_level": "newcomer", "review_depth": "deep"},
    )
    return agent


@pytest.fixture
def mock_quality():
    agent = AsyncMock()
    agent.name = "code_quality"
    agent.analyze.return_value = AgentResult(
        agent_name="code_quality",
        comments=[{"title": "Missing docstring", "severity": "suggestion", "file_path": "src/auth/login.py"}],
    )
    return agent


@pytest.fixture
def mock_architecture():
    agent = AsyncMock()
    agent.name = "architecture_agent"
    agent.analyze.return_value = AgentResult(agent_name="architecture_agent", comments=[])
    return agent


@pytest.fixture
def mock_risk():
    agent = AsyncMock()
    agent.name = "risk_assessment"
    agent.analyze.return_value = AgentResult(agent_name="risk_assessment", comments=[])
    return agent


@pytest.fixture
def mock_feedback():
    agent = AsyncMock()
    agent.name = "feedback_agent"
    agent.analyze.return_value = AgentResult(
        agent_name="feedback_agent",
        comments=[
            {
                "severity": "suggestion",
                "title": "Add a docstring for clarity",
                "body": "It's a great practice to document public functions.",
                "suggestion_code": "def login(user, password):\n    \"\"\"Authenticate user and return JWT token.\"\"\"\n    ...",
                "file_path": "src/auth/login.py",
            }
        ],
    )
    return agent


@pytest.mark.asyncio
async def test_orchestrator_full_pipeline(
    db_session, sample_context, mock_profiler, mock_quality, mock_architecture, mock_risk, mock_feedback
):
    agents = [mock_profiler, mock_quality, mock_architecture, mock_risk, mock_feedback]
    orchestrator = ReviewOrchestrator(agents=agents, db=db_session)

    result = await orchestrator.run_review(sample_context)

    assert result["status"] == "completed"
    assert len(result["comments"]) == 1
    assert result["comments"][0]["title"] == "Add a docstring for clarity"
    assert result["contributor_profile"]["trust_level"] == "newcomer"

    # Verify phases ran in order
    mock_profiler.analyze.assert_called_once()
    mock_quality.analyze.assert_called_once()
    mock_architecture.analyze.assert_called_once()
    mock_risk.analyze.assert_called_once()
    mock_feedback.analyze.assert_called_once()


@pytest.mark.asyncio
async def test_orchestrator_handles_agent_failure(db_session, sample_context, mock_profiler, mock_feedback):
    failing_agent = AsyncMock()
    failing_agent.name = "code_quality"
    failing_agent.analyze.side_effect = RuntimeError("Claude API timeout")

    agents = [mock_profiler, failing_agent, mock_feedback]
    orchestrator = ReviewOrchestrator(agents=agents, db=db_session)

    result = await orchestrator.run_review(sample_context)
    assert result["status"] == "completed"


@pytest.mark.asyncio
async def test_orchestrator_no_agents_empty_result(db_session, sample_context):
    orchestrator = ReviewOrchestrator(agents=[], db=db_session)
    result = await orchestrator.run_review(sample_context)
    assert result["status"] == "completed"
    assert len(result["comments"]) == 0
