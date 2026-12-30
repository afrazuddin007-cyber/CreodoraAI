from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "CredShield AI"
    API_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "credshield"

    # Temporary issuer key. Set it in .env; replaced by JWT in phase 3.
    ISSUER_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()