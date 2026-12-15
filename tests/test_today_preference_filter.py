from types import SimpleNamespace
from unittest.mock import Mock

from backend.app.api.routes import discoveries


def test_today_filters_shared_collection(monkeypatch):
    user = SimpleNamespace(enabled_categories=["Science"], daily_theme="Completely Random")
    science = SimpleNamespace(category=SimpleNamespace(name="Science"))
    history = SimpleNamespace(category=SimpleNamespace(name="History"))
    service = Mock()
    service.generate_daily_discovery.return_value = SimpleNamespace(discoveries=[science, history])
    monkeypatch.setattr(discoveries, "DailyGenerationService", lambda *a, **kw: service)
    monkeypatch.setattr(discoveries, "load_local_catalog", lambda: [])
    monkeypatch.setattr(discoveries, "_to_response", lambda item: item)
    assert discoveries.get_today_discoveries(db=None, user=user) == [science]
    assert service.generate_daily_discovery.call_args.kwargs["categories"] == {"Science"}
