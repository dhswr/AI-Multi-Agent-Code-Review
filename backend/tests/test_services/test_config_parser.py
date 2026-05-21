from app.services.config_parser import parse_config


def test_parse_empty_config():
    config = parse_config("")
    assert config.version == "1"
    assert config.review_depth == "auto"


def test_parse_full_config():
    yaml = """
version: "1"
review:
  depth: strict
  max_comments_per_review: 5
files:
  ignore:
    - "*.md"
    - "vendor/**"
trust_levels:
  newcomer_threshold: 5
  core_threshold: 20
"""
    config = parse_config(yaml)
    assert config.version == "1"
    assert config.review_depth == "strict"
    assert config.max_comments_per_review == 5
    assert "*.md" in config.ignore_patterns
    assert config.trust_levels["newcomer_threshold"] == 5


def test_parse_minimal_config():
    config = parse_config("version: '1'\n")
    assert config.review_depth == "auto"
    assert config.max_comments_per_review == 10
