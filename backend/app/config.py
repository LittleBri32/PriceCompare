from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@db:5432/pricecompare"

    # Redis
    REDIS_URL: str = "redis://redis:6379"

    # Scraping
    SCRAPING_SCHEDULE: str = "0 2 * * *"  # Daily at 2 AM (cron format)
    SCRAPING_DELAY: int = 3  # Seconds between requests

    # API
    API_V1_PREFIX: str = "/api"
    PROJECT_NAME: str = "PriceComparer"

    # CORS
    BACKEND_CORS_ORIGINS: list = ["http://localhost:3000", "http://frontend:3000"]

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
