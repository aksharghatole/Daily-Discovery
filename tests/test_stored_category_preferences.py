from datetime import date
from types import SimpleNamespace

from services.preferences_service import DEFAULT_CATEGORIES, PreferencesService


def test_unset_categories_use_defaults():
    user = SimpleNamespace(enabled_categories=None, daily_theme=None)
    assert PreferencesService().snapshot(user).enabled_categories == tuple(DEFAULT_CATEGORIES)


def test_new_or_legacy_empty_categories_use_defaults():
    user = SimpleNamespace(enabled_categories=[], daily_theme="Science")
    service = PreferencesService()
    assert service.snapshot(user).enabled_categories == tuple(DEFAULT_CATEGORIES)
    assert service.categories_for_date(user, date(2026, 1, 1)) == {
        "Science", "Space", "Animal"
    }


def test_explicit_category_selection_is_not_replaced():
    user = SimpleNamespace(enabled_categories=["History"], daily_theme=None)
    assert PreferencesService().snapshot(user).enabled_categories == ("History",)
