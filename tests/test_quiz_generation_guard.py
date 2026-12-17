from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException

from backend.app.api.routes.quiz import get_today_quiz, submit_quiz
from services.daily_generation_service import GenerationError

MODULE = "backend.app.api.routes.quiz"


def test_empty_quiz_categories_skip_generation():
    with (
        patch(f"{MODULE}.resolve_user"),
        patch(f"{MODULE}.PreferencesService") as preferences,
        patch(f"{MODULE}.load_local_catalog") as catalog,
        patch(f"{MODULE}.DailyGenerationService") as generation,
    ):
        preferences.return_value.categories_for_date.return_value = set()
        assert get_today_quiz(db=Mock(), user=Mock()) == []
        catalog.assert_not_called()
        generation.assert_not_called()


def test_quiz_generation_errors_are_redacted():
    with (
        patch(f"{MODULE}.resolve_user"),
        patch(f"{MODULE}.PreferencesService") as preferences,
        patch(f"{MODULE}.load_local_catalog", return_value=[]),
        patch(f"{MODULE}.DailyGenerationService") as generation,
    ):
        preferences.return_value.categories_for_date.return_value = {"Science"}
        generation.return_value.generate_daily_discovery.side_effect = GenerationError("private file path")
        for call in (
            lambda: get_today_quiz(db=Mock(), user=Mock()),
            lambda: submit_quiz(Mock(quiz_date="2026-01-01"), db=Mock(), user=Mock()),
        ):
            with pytest.raises(HTTPException) as error:
                call()
            assert error.value.status_code == 500
            assert error.value.detail == "Daily quiz generation failed."
