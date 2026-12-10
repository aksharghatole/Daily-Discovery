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
