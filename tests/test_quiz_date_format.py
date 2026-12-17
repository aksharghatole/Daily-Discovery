from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from backend.app.api.routes.quiz import submit_quiz
from backend.app.schemas.quiz import QuizSubmissionRequest


@pytest.mark.parametrize("value", ["20260101", "2026-W01-4", "2026-02-30"])
def test_noncanonical_quiz_date_rejected(value):
    db = Mock()
    with pytest.raises(HTTPException) as exc:
        submit_quiz(QuizSubmissionRequest(quiz_date=value), db=db, user=Mock())
    assert exc.value.status_code == 400
    assert not db.mock_calls
