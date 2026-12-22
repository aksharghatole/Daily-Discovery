from config.settings import get_settings


def test_settings_use_environment_values(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("APP_TIMEZONE", "America/New_York")
    monkeypatch.setenv("DAILY_NOTIFICATION_ENABLED", "true")

    settings = get_settings()

    assert settings.database_url == "sqlite:///:memory:"
    assert settings.app_timezone == "America/New_York"
    assert settings.daily_notification_enabled is True

def test_jwt_token_lifetimes_must_be_positive(monkeypatch):
    for name in ("ACCESS_TOKEN_EXPIRE_MINUTES", "REFRESH_TOKEN_EXPIRE_DAYS"):
        for value in ("0", "-1"):
            monkeypatch.setenv(name, value)
            try:
                get_settings()
            except ValueError as exc:
                assert name in str(exc)
            else:
                raise AssertionError(f"{name}={value} should be rejected")
            monkeypatch.delenv(name, raising=False)


def test_hosted_cors_rejects_wildcards_and_invalid_ports(monkeypatch):
    import pytest

    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("JWT_SECRET_KEY", "synthetic-test-key-not-for-production-123456")
    for origin in (
        "https://*.example.test",
        "https://example.test:bad",
        "https://example.test:65536",
        "https://example.test:0",
        "https://example.test:",
        "https://[::1]:",
    ):
        monkeypatch.setenv("CORS_ORIGINS", origin)
        with pytest.raises(ValueError, match="CORS_ORIGINS"):
            get_settings()
    monkeypatch.setenv("CORS_ORIGINS", "https://example.test:8443")
    assert get_settings().cors_origins == ["https://example.test:8443"]


def test_hosted_mode_rejects_missing_default_and_short_jwt_secrets(monkeypatch):
    import pytest

    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")

    insecure_secrets = (
        None,
        "dev-secret-key-change-me-in-production",
        "too-short",
    )
    for secret in insecure_secrets:
        if secret is None:
            monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
        else:
            monkeypatch.setenv("JWT_SECRET_KEY", secret)

        with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
            get_settings()


def test_local_mode_keeps_the_development_secret_and_loopback_default(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("BACKEND_HOST", raising=False)

    settings = get_settings()

    assert settings.jwt_secret_key == "dev-secret-key-change-me-in-production"
    assert settings.backend_host == "127.0.0.1"


def test_unknown_app_mode_is_rejected(monkeypatch):
    import pytest

    monkeypatch.setenv("APP_ENV", "staging")

    with pytest.raises(ValueError, match="APP_ENV"):
        get_settings()
