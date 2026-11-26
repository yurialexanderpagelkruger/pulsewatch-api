from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, read from environment variables with the PULSEWATCH_ prefix."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="PULSEWATCH_", extra="ignore")

    database_url: str = "sqlite:///./pulsewatch.db"
    api_key: str = "dev-key-change-me"
    default_timeout: float = 5.0
    max_checks_returned: int = 100


settings = Settings()
