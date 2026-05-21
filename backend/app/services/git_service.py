import logging
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class AbstractGitService(ABC):
    @abstractmethod
    async def get_pr_diff(self, repo_url: str, pr_id: str) -> str:
        ...

    @abstractmethod
    async def get_pr_files(self, repo_url: str, pr_id: str) -> list[dict]:
        ...

    @abstractmethod
    async def post_review_comments(self, repo_url: str, pr_id: str, comments: list[dict]) -> None:
        ...

    @abstractmethod
    async def set_check_status(self, repo_url: str, pr_id: str, status: str, description: str) -> None:
        ...

    @abstractmethod
    async def get_contributor_history(self, repo_url: str, username: str) -> dict:
        ...

    def _parse_repo_url(self, repo_url: str) -> tuple[str, str]:
        """Extract owner and repo from URL like https://github.com/owner/repo."""
        parts = repo_url.rstrip("/").split("/")
        if len(parts) >= 2:
            return parts[-2], parts[-1]
        return "", ""


class GitHubService(AbstractGitService):
    def __init__(self, token: str = ""):
        self.token = token or settings.github_app_private_key_path
        self.base_url = "https://api.github.com"

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def get_pr_diff(self, repo_url: str, pr_id: str) -> str:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_id}"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers={**self._headers(), "Accept": "application/vnd.github.v3.diff"})
            resp.raise_for_status()
            return resp.text

    async def get_pr_files(self, repo_url: str, pr_id: str) -> list[dict]:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_id}/files"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    async def post_review_comments(self, repo_url: str, pr_id: str, comments: list[dict]) -> None:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_id}/comments"
        async with httpx.AsyncClient() as client:
            for comment in comments:
                payload = {
                    "body": comment.get("body", ""),
                    "commit_id": comment.get("commit_sha", ""),
                    "path": comment.get("file_path", ""),
                    "side": "RIGHT",
                }
                if "line_start" in comment:
                    payload["line"] = comment["line_start"]
                resp = await client.post(url, headers=self._headers(), json=payload)
                if resp.status_code >= 400:
                    logger.error(f"Failed to post comment: {resp.text}")

    async def set_check_status(self, repo_url: str, pr_id: str, status: str, description: str) -> None:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/statuses/{pr_id}"
        state_map = {"pending": "pending", "in_progress": "pending", "completed": "success", "failed": "failure"}
        async with httpx.AsyncClient() as client:
            await client.post(url, headers=self._headers(), json={
                "state": state_map.get(status, "pending"),
                "description": description[:140],
                "context": "ai-code-review",
            })

    async def get_contributor_history(self, repo_url: str, username: str) -> dict:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/commits"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self._headers(), params={"author": username, "per_page": 100})
            resp.raise_for_status()
            commits = resp.json()
            return {
                "username": username,
                "total_commits": len(commits),
                "first_commit_date": commits[-1]["commit"]["author"]["date"] if commits else None,
                "last_commit_date": commits[0]["commit"]["author"]["date"] if commits else None,
            }


class GitLabService(AbstractGitService):
    def __init__(self, token: str = ""):
        self.token = token or settings.gitlab_api_token
        self.base_url = "https://gitlab.com/api/v4"

    def _headers(self) -> dict:
        return {"PRIVATE-TOKEN": self.token}

    async def _get_project_id(self, repo_url: str) -> str:
        owner, repo = self._parse_repo_url(repo_url)
        path = f"{owner}/{repo}"
        url = f"{self.base_url}/projects/{path.replace('/', '%2F')}"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self._headers())
            resp.raise_for_status()
            return str(resp.json()["id"])

    async def get_pr_diff(self, repo_url: str, pr_id: str) -> str:
        project_id = await self._get_project_id(repo_url)
        url = f"{self.base_url}/projects/{project_id}/merge_requests/{pr_id}/changes"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self._headers())
            resp.raise_for_status()
            data = resp.json()
            diffs = []
            for change in data.get("changes", []):
                diffs.append(f"--- a/{change['old_path']}")
                diffs.append(f"+++ b/{change['new_path']}")
                diffs.append(change.get("diff", ""))
            return "\n".join(diffs)

    async def get_pr_files(self, repo_url: str, pr_id: str) -> list[dict]:
        project_id = await self._get_project_id(repo_url)
        url = f"{self.base_url}/projects/{project_id}/merge_requests/{pr_id}/changes"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self._headers())
            resp.raise_for_status()
            data = resp.json()
            files = []
            for change in data.get("changes", []):
                additions = change.get("diff", "").count("\n+") - change.get("diff", "").count("\n+++")
                deletions = change.get("diff", "").count("\n-") - change.get("diff", "").count("\n---")
                files.append({
                    "filename": change.get("new_path", ""),
                    "old_filename": change.get("old_path", ""),
                    "status": "renamed" if change.get("renamed_file") else ("added" if change.get("new_file") else "modified"),
                    "patch": change.get("diff", ""),
                    "additions": max(0, additions),
                    "deletions": max(0, deletions),
                })
            return files

    async def post_review_comments(self, repo_url: str, pr_id: str, comments: list[dict]) -> None:
        project_id = await self._get_project_id(repo_url)
        url = f"{self.base_url}/projects/{project_id}/merge_requests/{pr_id}/notes"
        async with httpx.AsyncClient() as client:
            for comment in comments:
                body = f"**{comment.get('severity', 'suggestion')}**: {comment.get('title', '')}\n\n{comment.get('body', '')}"
                if comment.get("suggestion_code"):
                    body += f"\n\n```suggestion\n{comment['suggestion_code']}\n```"
                await client.post(url, headers=self._headers(), json={"body": body})

    async def set_check_status(self, repo_url: str, pr_id: str, status: str, description: str) -> None:
        logger.info(f"GitLab does not support commit status via MR notes. Status: {status}")

    async def get_contributor_history(self, repo_url: str, username: str) -> dict:
        project_id = await self._get_project_id(repo_url)
        url = f"{self.base_url}/projects/{project_id}/repository/commits"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self._headers(), params={"author": username, "per_page": 100})
            resp.raise_for_status()
            commits = resp.json()
            return {
                "username": username,
                "total_commits": len(commits),
                "first_commit_date": commits[-1]["created_at"] if commits else None,
                "last_commit_date": commits[0]["created_at"] if commits else None,
            }


class GiteeService(AbstractGitService):
    def __init__(self, token: str = ""):
        self.token = token or settings.gitee_api_token
        self.base_url = "https://gitee.com/api/v5"

    def _headers(self) -> dict:
        return {"Content-Type": "application/json"}

    def _params(self, extra: dict | None = None) -> dict:
        p = {"access_token": self.token}
        if extra:
            p.update(extra)
        return p

    async def get_pr_diff(self, repo_url: str, pr_id: str) -> str:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_id}/files"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, params=self._params())
            resp.raise_for_status()
            files = resp.json()
            diffs = []
            for f in files:
                diffs.append(f"--- a/{f.get('filename', '')}")
                diffs.append(f"+++ b/{f.get('filename', '')}")
                diffs.append(f.get("patch", ""))
            return "\n".join(diffs)

    async def get_pr_files(self, repo_url: str, pr_id: str) -> list[dict]:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_id}/files"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, params=self._params())
            resp.raise_for_status()
            return [
                {
                    "filename": f.get("filename", ""),
                    "status": f.get("status", "modified"),
                    "patch": f.get("patch", ""),
                    "additions": f.get("additions", 0),
                    "deletions": f.get("deletions", 0),
                }
                for f in resp.json()
            ]

    async def post_review_comments(self, repo_url: str, pr_id: str, comments: list[dict]) -> None:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_id}/comments"
        async with httpx.AsyncClient() as client:
            for comment in comments:
                body = f"**{comment.get('severity', 'suggestion')}**: {comment.get('title', '')}\n\n{comment.get('body', '')}"
                await client.post(url, params=self._params(), json={"body": body})

    async def set_check_status(self, repo_url: str, pr_id: str, status: str, description: str) -> None:
        logger.info(f"Gitee commit status not implemented. Status: {status}")

    async def get_contributor_history(self, repo_url: str, username: str) -> dict:
        owner, repo = self._parse_repo_url(repo_url)
        url = f"{self.base_url}/repos/{owner}/{repo}/commits"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, params=self._params({"author": username, "per_page": 100}))
            resp.raise_for_status()
            commits = resp.json()
            return {
                "username": username,
                "total_commits": len(commits),
                "first_commit_date": commits[-1]["commit"]["author"]["date"] if commits else None,
                "last_commit_date": commits[0]["commit"]["author"]["date"] if commits else None,
            }


def get_git_service(platform: str, token: str = "") -> AbstractGitService:
    """Factory function to get the appropriate git service."""
    services = {
        "github": GitHubService,
        "gitlab": GitLabService,
        "gitee": GiteeService,
    }
    service_cls = services.get(platform.lower())
    if not service_cls:
        raise ValueError(f"Unsupported platform: {platform}")
    return service_cls(token)
