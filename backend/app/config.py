from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "sqlite:///./leetscope.db"
    redis_url: str = "redis://localhost:6379/0"
    leetcode_graphql_url: str = "https://leetcode.com/graphql"
    profile_cache_ttl_seconds: int = 1800
    fetch_cooldown_seconds: int = 60
    llm_feedback_enabled: bool = False
    anthropic_api_key: str | None = None


settings = Settings()
