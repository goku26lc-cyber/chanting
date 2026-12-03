from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Japa Counter API"
    API_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "mysql+aiomysql://root:root@localhost:3306/chant"

    SECRET_KEY: str = "change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    PASSWORD_ITERATIONS: int = 1_000_000  # Django-compatible PBKDF2

    TIMEZONE: str = "Asia/Kolkata"  # a "day" for daily limits is this timezone's day

    MEDIA_DIR: str = "media"
    MEDIA_URL: str = "/media/"
    MAX_UPLOAD_MB: int = 5

    CORS_ORIGINS: list[str] = ["*"]

    REQUIRE_GURU_APPROVAL: bool = True
    MAX_CHANTS_PER_MESSAGE: int = 108

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
