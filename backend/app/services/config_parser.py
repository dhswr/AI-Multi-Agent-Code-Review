import yaml

from app.agents.context import ProjectConfig


def parse_project_config(raw: dict) -> ProjectConfig:
    """Parse a config dict into a ProjectConfig object."""
    if not raw:
        return ProjectConfig()

    config = ProjectConfig()

    if "version" in raw:
        config.version = str(raw["version"])

    review = raw.get("review", {})
    config.review_depth = review.get("depth", "auto")
    config.max_comments_per_review = review.get("max_comments_per_review", 10)
    config.auto_approve_trust_level = review.get("auto_approve_trust_level", "core")

    agents = raw.get("agents", {})
    enabled = []
    for agent_name, agent_cfg in agents.items():
        if isinstance(agent_cfg, dict) and agent_cfg.get("enabled", True):
            enabled.append(agent_name)
    if enabled:
        config.enabled_agents = enabled

    files = raw.get("files", {})
    config.ignore_patterns = files.get("ignore", config.ignore_patterns)

    trust = raw.get("trust_levels", {})
    config.trust_levels = {
        "newcomer_threshold": trust.get("newcomer_threshold", 3),
        "core_threshold": trust.get("core_threshold", 15),
        "merge_rate_active": trust.get("merge_rate_active", 0.6),
        "merge_rate_core": trust.get("merge_rate_core", 0.85),
    }

    return config


def parse_config(content: str) -> ProjectConfig:
    """Parse .ai-review.yml content into a ProjectConfig object."""
    if not content.strip():
        return ProjectConfig()

    raw = yaml.safe_load(content)
    if not raw:
        return ProjectConfig()

    return parse_project_config(raw)
