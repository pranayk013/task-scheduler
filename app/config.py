from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://taskuser:taskpass@postgres:5432/taskdb"
    SYNC_DATABASE_URL: str = "postgresql://taskuser:taskpass@postgres:5432/taskdb"
    REDIS_URL: str = "redis://redis:6379/0"

    WORKER_CONCURRENCY: int = 1
    DEFAULT_MAX_RETRIES: int = 3
    BACKOFF_BASE_SECONDS: float = 2.0
    JOB_TIMEOUT_SECONDS: int = 300

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
