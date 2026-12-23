import pytest

from config.settings import get_settings


def test_hosted_mode_rejects_missing_or_default_jwt_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(ValueError, match="Hosted mode requires"):
        get_settings()

    monkeypatch.setenv("JWT_SECRET_KEY", "dev-secret-key-change-me-in-production")
    with pytest.raises(ValueError, match="Hosted mode requires"):
        get_settings()


@pytest.mark.parametrize("secret", ["", " " * 64, "\t" * 40, " short "])
def test_hosted_mode_rejects_blank_or_whitespace_padded_short_jwt_secret(monkeypatch, secret):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    with pytest.raises(ValueError, match="Hosted mode requires"):
        get_settings()


def test_hosted_mode_trims_secret_and_accepts_a_long_custom_jwt_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    secret = "hosted-test-secret-that-is-long-enough-123"
    monkeypatch.setenv("JWT_SECRET_KEY", f"  {secret}  ")
    settings = get_settings()
    assert settings.app_mode == "hosted"
    assert settings.jwt_secret_key == secret


def test_local_mode_uses_loopback_backend_binding(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("BACKEND_HOST", raising=False)
    assert get_settings().backend_host == "127.0.0.1"


@pytest.mark.parametrize("origins", [
    "*",
    "http://app.example.com",
    "https://app.example.com/path",
    "https://app.example.com, *",
])
def test_hosted_mode_rejects_insecure_or_non_origin_cors_values(monkeypatch, origins):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")
    monkeypatch.setenv("CORS_ORIGINS", origins)
    with pytest.raises(ValueError, match="Hosted CORS_ORIGINS"):
        get_settings()


def test_hosted_mode_accepts_explicit_https_origins(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com, https://admin.example.com")
    assert get_settings().cors_origins == ["https://app.example.com", "https://admin.example.com"]


@pytest.mark.parametrize("algorithm", ["none", "RS256", "HS256;HS512", ""])
def test_rejects_unapproved_jwt_algorithm(monkeypatch, algorithm):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")
    monkeypatch.setenv("JWT_ALGORITHM", algorithm)
    with pytest.raises(ValueError, match="JWT_ALGORITHM"):
        get_settings()


def test_accepts_supported_hmac_jwt_algorithms(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")
    for algorithm in ("HS256", "HS384", "HS512"):
        monkeypatch.setenv("JWT_ALGORITHM", algorithm.lower())
        assert get_settings().jwt_algorithm == algorithm
