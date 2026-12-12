from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Aetheria OS API"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./aetheria_dev.db"

    jwt_secret: str = "dev-obsidian-telemetry-secret-change-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080

    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_api_key: str = ""

    billing_provider: str = "mock"
    web_mor_api_key: str = ""
    web_mor_webhook_secret: str = "dev-webhook-secret"
    revenuecat_webhook_auth: str = "dev-rc-auth"

    exercisedb_api_key: str = ""
    cors_origins: list[str] = [
        "http://localhost:3000",
        "https://localhost",
        "capacitor://localhost",
        "tauri://localhost",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
