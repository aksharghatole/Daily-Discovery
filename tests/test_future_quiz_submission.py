from datetime import date
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException

from backend.app.api.routes.quiz import submit_quiz
from backend.app.schemas.quiz import QuizSubmissionRequest


def test_future_quiz_does_not_generate_content():
    module = "backend.app.api.routes.quiz"
    db = Mock()
    with (
        patch(f"{module}.resolve_user"),
        patch(f"{module}.application_date", return_value=date(2026, 1, 1)),
        patch(f"{module}.load_local_catalog") as catalog,
        patch(f"{module}.DailyGenerationService") as generation,
    ):
        with pytest.raises(HTTPException) as error:
            submit_quiz(QuizSubmissionRequest(quiz_date="2026-01-02"), db=db, user=Mock())
        assert error.value.status_code == 400
        catalog.assert_not_called()
        generation.assert_not_called()
        db.commit.assert_not_called()
