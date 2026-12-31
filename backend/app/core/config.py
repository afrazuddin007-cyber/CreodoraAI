from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "CredShield AI"
    API_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "credshield"

    # Login. JWT_SECRET must be set in .env (32+ random characters).
    JWT_SECRET: str = ""
    JWT_EXPIRE_MINUTES: int = 480
    LOGIN_MAX_FAILURES: int = 5
    LOGIN_LOCK_MINUTES: int = 15
    VERIFY_RATE_LIMIT_PER_MINUTE: int = 20
    REVIEW_FILE_RETENTION_DAYS: int = 14

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()