import uuid
from dataclasses import dataclass, field


@dataclass
class FileDiff:
    file_path: str
    change_type: str  # added, modified, deleted, renamed
    old_path: str | None = None
    patch: str | None = None
    additions: int = 0
    deletions: int = 0
    language: str | None = None


@dataclass
class ProjectConfig:
    version: str = "1"
    review_depth: str = "auto"
    max_comments_per_review: int = 10
    auto_approve_trust_level: str = "core"
    enabled_agents: list[str] = field(default_factory=lambda: [
        "code_quality", "architecture", "risk_assessment"
    ])
    ignore_patterns: list[str] = field(default_factory=lambda: [
        "*.md", "docs/**", "*.lock", "*.min.js", "vendor/**", "node_modules/**"
    ])
    trust_levels: dict = field(default_factory=lambda: {
        "newcomer_threshold": 3,
        "core_threshold": 15,
        "merge_rate_active": 0.6,
        "merge_rate_core": 0.85,
    })
    strict_mode: bool = False


@dataclass
class ReviewContext:
    project_id: uuid.UUID
    pr_id: uuid.UUID
    commit_sha: str
    author: dict
    title: str
    description: str
    files: list[FileDiff]
    project_config: ProjectConfig
    contributor_profile: dict | None = None
    quality_findings: list = field(default_factory=list)
    architecture_findings: list = field(default_factory=list)
    risk_findings: list = field(default_factory=list)
    final_feedback: list = field(default_factory=list)
    status: str = "pending"
