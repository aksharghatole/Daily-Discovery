from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException

from backend.app.api.routes.discoveries import get_generation_status, get_today_discoveries
from services.daily_generation_service import GenerationError


MODULE = "backend.app.api.routes.discoveries"


def test_status_redacts_internal_error():
    run = Mock(last_error="private database path")
    with patch(f"{MODULE}.DailyGenerationService") as service:
        service.return_value.get_status.return_value = run
        assert get_generation_status(date_=None, db=Mock())["last_error"] == "Generation failed."


def test_generation_failure_redacts_internal_error():
    with (
        patch(f"{MODULE}.resolve_user"),
        patch(f"{MODULE}.PreferencesService") as preferences,
        patch(f"{MODULE}.load_local_catalog", return_value=[]),
        patch(f"{MODULE}.DailyGenerationService") as service,
    ):
        preferences.return_value.categories_for_date.return_value = ["Science"]
        service.return_value.generate_daily_discovery.side_effect = GenerationError(
            "private database path"
        )
        with pytest.raises(HTTPException) as error:
            get_today_discoveries(db=Mock(), user=Mock())
        assert error.value.status_code == 500
        assert error.value.detail == "Daily discovery generation failed."
