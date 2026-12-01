import pytest

from config.settings import get_settings


def test_hosted_mode_rejects_missing_or_default_jwt_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(ValueError, match="Hosted mode requires"):
        get_settings()

    monkeypatch.setenv("JWT_SECRET_KEY", "dev-secret-key-change-me-in-production")
    with pytest.raises(ValueError, match="Hosted mode requires"):
        get_settings()


def test_hosted_mode_accepts_a_long_custom_jwt_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")
    settings = get_settings()
    assert settings.app_mode == "hosted"


def test_local_mode_uses_loopback_backend_binding(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("BACKEND_HOST", raising=False)
    assert get_settings().backend_host == "127.0.0.1"
