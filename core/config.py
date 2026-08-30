from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration, loaded from env vars / .env (PROFILER_ prefix)."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="PROFILER_")

    database_url: str = "postgresql+psycopg2://profiler:profiler@localhost:5432/profiler"
    redis_url: str = "redis://localhost:6379/0"
    dashboard_host: str = "0.0.0.0"
    dashboard_port: int = 8000
    default_rate_limit_per_min: int = 20


settings = Settings()
