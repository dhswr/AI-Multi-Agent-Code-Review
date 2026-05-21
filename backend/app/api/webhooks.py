import hashlib
import hmac
import json
import logging
import uuid
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.session import async_session
from app.models.project import Project
from app.models.pull_request import PullRequest
from app.models.contributor import Contributor
from app.agents.context import FileDiff, ProjectConfig, ReviewContext
from app.agents.orchestrator import ReviewOrchestrator
from app.agents.contributor_profiler import ContributorProfiler
from app.agents.code_quality import CodeQualityAgent
from app.agents.architecture_agent import ArchitectureConsistencyAgent
from app.agents.risk_assessment import RiskAssessmentAgent
from app.agents.feedback_agent import FriendlyFeedbackAgent
from app.services.git_service import get_git_service
from app.services.diff_parser import parse_diff
from app.services.ignore_matcher import filter_ignored_files
from app.services.config_parser import parse_project_config
from app.services.rag_service import RAGService, ChromaVectorStore

logger = logging.getLogger(__name__)

router = APIRouter()


def verify_github_signature(payload: bytes, signature: str, secret: str) -> bool:
    if not signature or not secret:
        return False
    expected = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_gitlab_token(token: str, secret: str) -> bool:
    if not token or not secret:
        return False
    return hmac.compare_digest(token, secret)


def verify_gitee_token(token: str, secret: str) -> bool:
    if not token or not secret:
        return False
    return hmac.compare_digest(token, secret)


async def _handle_pr_event(
    db: AsyncSession,
    project: Project,
    pr_data: dict,
    action: str,
) -> dict:
    """Process a pull request event from any platform."""
    platform_pr_id = str(pr_data.get("number", pr_data.get("iid", "")))
    title = pr_data.get("title", "")
    description = pr_data.get("body", pr_data.get("description", "")) or ""
    source_branch = pr_data.get("head", {}).get("ref", pr_data.get("source_branch", ""))
    target_branch = pr_data.get("base", {}).get("ref", pr_data.get("target_branch", ""))
    commit_sha = pr_data.get("head", {}).get("sha", pr_data.get("sha", ""))
    author_data = pr_data.get("user", pr_data.get("author", {}))
    author_username = author_data.get("login", author_data.get("username", "unknown"))
    author_platform_id = str(author_data.get("id", author_data.get("id", "")))

    # Upsert contributor
    result = await db.execute(
        select(Contributor).where(
            Contributor.project_id == project.id,
            Contributor.platform_user_id == author_platform_id,
        )
    )
    contributor = result.scalar_one_or_none()
    if not contributor:
        contributor = Contributor(
            project_id=project.id,
            platform_user_id=author_platform_id,
            username=author_username,
            trust_level="newcomer",
            total_prs=0,
            merged_prs=0,
        )
        db.add(contributor)

    # Upsert PR
    result = await db.execute(
        select(PullRequest).where(
            PullRequest.project_id == project.id,
            PullRequest.platform_pr_id == platform_pr_id,
        )
    )
    pr = result.scalar_one_or_none()
    if not pr:
        pr = PullRequest(
            project_id=project.id,
            platform_pr_id=platform_pr_id,
            title=title,
            description=description,
            author_id=contributor.id,
            source_branch=source_branch,
            target_branch=target_branch,
            status="reviewing",
            merge_commit_sha=commit_sha,
        )
        db.add(pr)
    else:
        pr.title = title
        pr.description = description
        pr.source_branch = source_branch
        pr.target_branch = target_branch
        pr.status = "reviewing"
        pr.merge_commit_sha = commit_sha

    await db.commit()
    await db.refresh(pr)

    # Fetch diff and files from platform
    git_service = get_git_service(project.platform)
    try:
        raw_diff = await git_service.get_pr_diff(project.repo_url, platform_pr_id)
        pr_files = await git_service.get_pr_files(project.repo_url, platform_pr_id)
    except Exception:
        logger.exception("Failed to fetch PR data from platform")
        return {"status": "error", "message": "Failed to fetch PR data"}

    # Parse diff into FileDiff objects
    file_diffs = []
    for f in pr_files:
        change_type = f.get("status", "modified")
        if change_type == "added":
            change_type = "added"
        elif change_type == "removed":
            change_type = "deleted"
        elif change_type == "renamed":
            change_type = "renamed"
        else:
            change_type = "modified"

        file_diffs.append(FileDiff(
            file_path=f.get("filename", f.get("new_path", "")),
            change_type=change_type,
            old_path=f.get("old_filename", f.get("old_path")),
            patch=f.get("patch", ""),
            additions=f.get("additions", 0),
            deletions=f.get("deletions", 0),
        ))

    # Apply ignore patterns
    config = parse_project_config(project.config_content or {})
    file_diffs = filter_ignored_files(file_diffs, config.ignore_patterns)

    if not file_diffs:
        pr.status = "approved"
        await db.commit()
        return {"status": "skipped", "message": "No files to review"}

    # Detect languages
    for fd in file_diffs:
        fd.language = _detect_language(fd.file_path)

    # Build review context
    context = ReviewContext(
        project_id=project.id,
        pr_id=pr.id,
        commit_sha=commit_sha,
        author={"username": author_username, "platform_id": author_platform_id},
        title=title,
        description=description,
        files=file_diffs,
        project_config=config,
    )

    # Run agents
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.api_key, base_url=settings.api_base_url)
        rag_service = RAGService(ChromaVectorStore())

        agents = [
            ContributorProfiler(client, db),
            CodeQualityAgent(client),
            ArchitectureConsistencyAgent(client, rag_service),
            RiskAssessmentAgent(client),
            FriendlyFeedbackAgent(client),
        ]
        orchestrator = ReviewOrchestrator(agents, db)
        result = await orchestrator.run_review(context)

        # Post comments back to platform
        comments = result.get("comments", [])
        if comments:
            try:
                await git_service.post_review_comments(project.repo_url, platform_pr_id, comments)
            except Exception:
                logger.exception("Failed to post review comments")

        # Update PR status
        has_blockers = any(c.get("severity") == "blocker" for c in comments)
        pr.status = "blocked" if has_blockers else "reviewing"
        await db.commit()

        return {
            "status": "completed",
            "pr_id": str(pr.id),
            "comments_count": len(comments),
            "has_blockers": has_blockers,
        }
    except Exception as e:
        logger.exception("Agent pipeline failed")
        return {"status": "error", "message": str(e)}


def _detect_language(file_path: str) -> str:
    ext_map = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".jsx": "javascript", ".tsx": "typescript", ".go": "go",
        ".rs": "rust", ".java": "java", ".rb": "ruby",
        ".php": "php", ".cs": "csharp", ".cpp": "cpp", ".c": "c",
        ".md": "markdown", ".json": "json", ".yaml": "yaml", ".yml": "yaml",
    }
    for ext, lang in ext_map.items():
        if file_path.endswith(ext):
            return lang
    return "unknown"


@router.post("/webhook/github")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(default=""),
    x_hub_signature_256: str = Header(default=""),
):
    body = await request.body()

    # Verify signature
    if settings.github_webhook_secret:
        if not verify_github_signature(body, x_hub_signature_256, settings.github_webhook_secret):
            raise HTTPException(status_code=401, detail="Invalid signature")

    payload = json.loads(body)

    if x_github_event == "pull_request":
        action = payload.get("action", "")
        if action not in ("opened", "synchronize", "reopened"):
            return {"status": "ignored", "action": action}

        pr_data = payload.get("pull_request", {})
        repo_data = payload.get("repository", {})
        repo_url = repo_data.get("html_url", "")

        async with async_session() as db:
            result = await db.execute(
                select(Project).where(Project.repo_url == repo_url, Project.active == True)
            )
            project = result.scalar_one_or_none()
            if not project:
                return {"status": "ignored", "message": "Project not registered"}

            result = await _handle_pr_event(db, project, pr_data, action)
            return result

    return {"status": "ignored", "event": x_github_event}


@router.post("/webhook/gitlab")
async def gitlab_webhook(
    request: Request,
    x_gitlab_token: str = Header(default=""),
):
    body = await request.body()

    # Verify token
    if settings.gitlab_webhook_token:
        if not verify_gitlab_token(x_gitlab_token, settings.gitlab_webhook_token):
            raise HTTPException(status_code=401, detail="Invalid token")

    payload = json.loads(body)
    event_type = payload.get("object_kind", "")

    if event_type == "merge_request":
        attrs = payload.get("object_attributes", {})
        action = attrs.get("action", "")
        if action not in ("open", "update", "reopen"):
            return {"status": "ignored", "action": action}

        project_data = payload.get("project", {})
        repo_url = project_data.get("web_url", "")

        # Transform GitLab MR to unified format
        pr_data = {
            "iid": attrs.get("iid"),
            "title": attrs.get("title", ""),
            "body": attrs.get("description", ""),
            "source_branch": attrs.get("source_branch", ""),
            "target_branch": attrs.get("target_branch", ""),
            "sha": attrs.get("last_commit", {}).get("id", ""),
            "author": payload.get("user", {}),
        }

        async with async_session() as db:
            result = await db.execute(
                select(Project).where(Project.repo_url == repo_url, Project.active == True)
            )
            project = result.scalar_one_or_none()
            if not project:
                return {"status": "ignored", "message": "Project not registered"}

            result = await _handle_pr_event(db, project, pr_data, action)
            return result

    return {"status": "ignored", "event": event_type}


@router.post("/webhook/gitee")
async def gitee_webhook(
    request: Request,
    x_gitee_token: str = Header(default=""),
):
    body = await request.body()

    # Verify token
    if settings.gitee_webhook_token:
        if not verify_gitee_token(x_gitee_token, settings.gitee_webhook_token):
            raise HTTPException(status_code=401, detail="Invalid token")

    payload = json.loads(body)
    hook_name = payload.get("hook_name", "")

    if hook_name == "Merge Request Hook":
        action = payload.get("action", "")
        if action not in ("open", "update", "reopen"):
            return {"status": "ignored", "action": action}

        repo_data = payload.get("repository", {})
        repo_url = repo_data.get("html_url", "")
        mr_data = payload.get("pull_request", {})

        # Transform Gitee PR to unified format
        pr_data = {
            "number": mr_data.get("number"),
            "title": mr_data.get("title", ""),
            "body": mr_data.get("body", ""),
            "head": {"ref": mr_data.get("head", {}).get("ref", ""), "sha": mr_data.get("head", {}).get("sha", "")},
            "base": {"ref": mr_data.get("base", {}).get("ref", "")},
            "user": mr_data.get("user", {}),
        }

        async with async_session() as db:
            result = await db.execute(
                select(Project).where(Project.repo_url == repo_url, Project.active == True)
            )
            project = result.scalar_one_or_none()
            if not project:
                return {"status": "ignored", "message": "Project not registered"}

            result = await _handle_pr_event(db, project, pr_data, action)
            return result

    return {"status": "ignored", "event": hook_name}
