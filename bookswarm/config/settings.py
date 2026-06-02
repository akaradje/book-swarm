from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM
    llm_provider: str = "anthropic"  # "anthropic" | "deepseek"
    anthropic_api_key: str = ""
    worker_api_key: str = ""
    critic_api_key: str = ""
    deepseek_api_key: str = ""
    deepseek_worker_model: str = "deepseek-v4-flash"
    deepseek_critic_model: str = "deepseek-v4-pro"

    # Infrastructure
    redis_url: str = "redis://localhost:6379/0"
    database_url: str = "postgresql+asyncpg://bookswarm:bookswarm@localhost:5432/bookswarm"

    # CMS publishing (Phase 9)
    wp_endpoint: str = ""
    ghost_endpoint: str = ""
    webhook_url: str = ""

    # Observability
    sentry_dsn: str = ""
    log_level: str = "INFO"

    # Tuning
    max_parallel_workers: int = 50
    max_retry_per_chapter: int = 3
    default_chapter_words: int = 3000


settings = Settings()
