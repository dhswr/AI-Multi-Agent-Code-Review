from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "sqlite+aiosqlite:///./ai_review.db"

    # AI Provider (anthropic / deepseek)
    ai_provider: str = "deepseek"
    api_key: str = ""
    api_base_url: str = "https://api.deepseek.com/v1"
    api_model: str = "deepseek-chat"

    # Legacy Anthropic fields (kept for backward compat)
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"

    github_app_id: str = ""
    github_app_private_key_path: str = ""
    github_webhook_secret: str = ""

    gitlab_api_token: str = ""
    gitlab_webhook_token: str = ""

    gitee_api_token: str = ""
    gitee_webhook_token: str = ""

    chroma_persist_dir: str = "./chroma_data"

    dashboard_api_key: str = ""

    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True


settings = Settings()
