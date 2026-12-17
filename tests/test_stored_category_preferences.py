from datetime import date
from types import SimpleNamespace

from services.preferences_service import DEFAULT_CATEGORIES, PreferencesService


def test_unset_categories_use_defaults():
    user = SimpleNamespace(enabled_categories=None, daily_theme=None)
    assert PreferencesService().snapshot(user).enabled_categories == tuple(DEFAULT_CATEGORIES)


def test_empty_stored_categories_do_not_enable_defaults():
    user = SimpleNamespace(enabled_categories=[], daily_theme="Science")
    service = PreferencesService()
    assert service.snapshot(user).enabled_categories == ()
    assert service.categories_for_date(user, date(2026, 1, 1)) == set()
