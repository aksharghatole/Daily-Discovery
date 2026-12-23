"""Environment-backed application settings."""

from dataclasses import dataclass
from pathlib import Path
import os
from urllib.parse import urlsplit

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_mode: str
    database_url: str
    app_timezone: str
    daily_notification_enabled: bool
    nasa_api_key: str
    backend_host: str
    backend_port: int
    cors_origins: list[str]
    jwt_secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int


def _as_list(value: str | None, default: list[str] | None = None) -> list[str]:
    if value is None:
        return default or []
    return [entry.strip() for entry in value.split(",") if entry.strip()]


def get_settings() -> Settings:
    """Load settings from the environment, with safe local defaults."""

    app_mode = os.getenv("APP_ENV", "local").strip().lower()
    if app_mode not in {"local", "hosted"}:
        raise ValueError("APP_ENV must be either 'local' or 'hosted'.")
    jwt_secret_key = os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-me-in-production")
    if app_mode == "hosted":
        jwt_secret_key = jwt_secret_key.strip()
    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256").strip().upper()
    if jwt_algorithm not in {"HS256", "HS384", "HS512"}:
        raise ValueError("JWT_ALGORITHM must be one of HS256, HS384, or HS512.")
    if app_mode == "hosted" and (
        not jwt_secret_key
        or jwt_secret_key == "dev-secret-key-change-me-in-production"
        or len(jwt_secret_key) < 32
    ):
        raise ValueError("Hosted mode requires a non-default JWT_SECRET_KEY of at least 32 non-whitespace characters.")

    cors_origins = _as_list(
        os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    )
    if app_mode == "hosted":
        if not cors_origins:
            raise ValueError("Hosted mode requires at least one HTTPS CORS origin.")
        for origin in cors_origins:
            try:
                parsed = urlsplit(origin)
                port = parsed.port
            except ValueError as exc:
                raise ValueError("Hosted CORS_ORIGINS must contain valid HTTPS origins.") from exc
            if (
                origin == "*"
                or parsed.scheme != "https"
                or not parsed.hostname
                or "*" in parsed.hostname
                or port == 0
                or parsed.netloc.endswith(":")
                or parsed.path not in {"", "/"}
                or parsed.query
                or parsed.fragment
                or parsed.username
                or parsed.password
            ):
                raise ValueError("Hosted CORS_ORIGINS must contain exact HTTPS origins without paths or wildcards.")

    access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    refresh_token_expire_days = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))
    if access_token_expire_minutes <= 0:
        raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be greater than zero.")
    if refresh_token_expire_days <= 0:
        raise ValueError("REFRESH_TOKEN_EXPIRE_DAYS must be greater than zero.")

    default_database_url = "sqlite:///:memory:" if "PYTEST_CURRENT_TEST" in os.environ else "sqlite:///./data/daily_discovery.db"
    return Settings(
        app_mode=app_mode,
        database_url=os.getenv("DATABASE_URL", default_database_url),
        app_timezone=os.getenv("APP_TIMEZONE", "UTC"),
        daily_notification_enabled=_as_bool(
            os.getenv("DAILY_NOTIFICATION_ENABLED")
        ),
        nasa_api_key=os.getenv("NASA_API_KEY", "DEMO_KEY"),
        backend_host=os.getenv("BACKEND_HOST", "127.0.0.1"),
        backend_port=int(os.getenv("BACKEND_PORT", "8000")),
        cors_origins=cors_origins,
        jwt_secret_key=jwt_secret_key,
        jwt_algorithm=jwt_algorithm,
        access_token_expire_minutes=access_token_expire_minutes,
        refresh_token_expire_days=refresh_token_expire_days,
    )
