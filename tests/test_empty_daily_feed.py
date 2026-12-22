from unittest.mock import Mock, patch

from backend.app.api.routes.discoveries import get_today_discoveries


def test_empty_preferences_skip_generation():
    module = "backend.app.api.routes.discoveries"
    db = Mock()
    user = Mock()
    with (
        patch(f"{module}.resolve_user", return_value=user),
        patch(f"{module}.PreferencesService") as preferences,
        patch(f"{module}.load_local_catalog") as catalog,
        patch(f"{module}.DailyGenerationService") as generation,
    ):
        preferences.return_value.categories_for_date.return_value = []
        assert get_today_discoveries(db=db, user=user) == []
        catalog.assert_not_called()
        generation.assert_not_called()
