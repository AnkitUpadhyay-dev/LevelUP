import json
import logging
from typing import List, Union
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("levelup.config")

DEFAULT_INSECURE_SECRET = "levelup-super-secret-awakening-jwt-key-2026"


class Settings(BaseSettings):
    PROJECT_NAME: str = "LEVELUP"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development | staging | production
    DEBUG: bool = False

    API_V1_STR: str = "/api"
    API_V1_VERSIONED_STR: str = "/api/v1"
    SECRET_KEY: str = DEFAULT_INSECURE_SECRET
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Frontend & Email (HTTP-based email API for Render compatibility; SMTP is blocked on free tier)
    FRONTEND_URL: str = "http://localhost:5173"
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = "LevelUP <onboarding@resend.dev>"

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True

    # App Force-Update & Android Deep Links
    MIN_APP_VERSION: str = "1.0.0"
    LATEST_APP_VERSION: str = "1.0.0"
    ANDROID_STORE_URL: str = "https://play.google.com/store/apps/details?id=com.levelup.app"
    ANDROID_PACKAGE_NAME: str = "com.levelup.app"
    ANDROID_SHA256_FINGERPRINTS: str = ""  # Comma-separated SHA-256 cert fingerprints

    # Optional Error Monitoring
    SENTRY_DSN: str = ""

    # Async Database URL (default: SQLite async, auto-converts PostgreSQL/Neon/Supabase URLs for asyncpg)
    DATABASE_URL: str = "sqlite+aiosqlite:///./levelup.db"

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def assemble_db_connection(cls, v: str) -> str:
        url = v.strip()
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://") and not url.startswith("postgresql+asyncpg://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

        # asyncpg rejects libpq's ?sslmode=... and ?channel_binding=... query params
        if url.startswith("postgresql+asyncpg://") and "?" in url:
            parsed = urlparse(url)
            params = dict(parse_qsl(parsed.query, keep_blank_values=True))
            changed = False
            if "sslmode" in params:
                sslmode = params.pop("sslmode").lower()
                if sslmode in ("require", "verify-ca", "verify-full", "prefer") and "ssl" not in params:
                    params["ssl"] = "require"
                changed = True
            if "channel_binding" in params:
                params.pop("channel_binding")
                changed = True
            if changed:
                url = urlunparse(parsed._replace(query=urlencode(params)))
        return url

    # CORS Origins (supports JSON array or comma-separated string in env var)
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:4173",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:4173",
        "https://localhost",
        "capacitor://localhost",
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            raw = v.strip()
            if raw.startswith("["):
                return json.loads(raw)
            return [origin.strip() for origin in raw.split(",") if origin.strip()]
        return v

    # Google Gemini AI Settings
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Optional Fallback Generic LLM Settings
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="allow",
    )

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


settings = Settings()

if settings.is_production:
    if settings.SECRET_KEY == DEFAULT_INSECURE_SECRET:
        logger.warning(
            "SECURITY WARNING: Running in production with default SECRET_KEY! "
            "Set a strong random SECRET_KEY environment variable."
        )
    if "sqlite" in settings.DATABASE_URL:
        logger.warning(
            "INFRASTRUCTURE WARNING: Running in production with SQLite! "
            "Render's local filesystem is ephemeral and resets on restart/deploy. Use PostgreSQL."
        )
