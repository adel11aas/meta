from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "META WARZONE"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_SECRET_KEY: str = "change-me-to-a-long-random-secret"
    API_V1_PREFIX: str = "/api/v1"
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    DATABASE_URL: str = "postgresql+psycopg://adel:change-me-db-password@localhost:5432/adel_warzone"
    REDIS_URL: str = "redis://localhost:6379/0"

    SESSION_COOKIE_NAME: str = "adel_session"
    SESSION_TTL_HOURS: int = 24
    SESSION_SECURE: bool = False
    SESSION_SAMESITE: str = "lax"
    CSRF_COOKIE_NAME: str = "adel_csrf"
    LOGIN_RATE_LIMIT: str = "10/minute"
    PASSWORD_MIN_LENGTH: int = 6

    SUPER_ADMIN_EMAIL: str = "admin@adel.com"
    SUPER_ADMIN_PASSWORD: str = "123456789"
    SUPER_ADMIN_NAME: str = "Super Admin"

    STORAGE_BACKEND: str = "local"  # local | s3
    LOCAL_STORAGE_PATH: str = "./uploads"
    S3_ENDPOINT_URL: str = ""
    S3_BUCKET: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_REGION: str = "us-east-1"
    S3_PUBLIC_BASE_URL: str = ""

    SYNC_ENABLED: bool = False
    SYNC_PROVIDER_NAME: str = ""
    SYNC_PROVIDER_BASE_URL: str = ""
    SYNC_PROVIDER_API_KEY: str = ""

    @property
    def cors_origins(self) -> List[str]:
        return [self.FRONTEND_URL, "http://localhost:3000", "http://127.0.0.1:3000"]


settings = Settings()
