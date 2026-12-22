from unittest.mock import Mock, patch

from backend.app.api.routes.quiz import get_today_quiz, submit_quiz
from backend.app.schemas.quiz import QuizSubmissionRequest
from services.quiz_service import QuizQuestion, QuizService

MODULE = "backend.app.api.routes.quiz"


def questions():
    return [
        QuizQuestion(101, "First?", ("one", "two", "three", "four"), "A", "First explanation", 7),
        QuizQuestion(102, "Second?", ("one", "two", "three", "four"), "B", "Second explanation", 8),
    ]


def test_quiz_does_not_disclose_answers_before_submission():
    with (
        patch(f"{MODULE}.resolve_user"),
        patch(f"{MODULE}.PreferencesService") as preferences,
        patch(f"{MODULE}.load_local_catalog", return_value=[]),
        patch(f"{MODULE}.DailyGenerationService"),
        patch.object(QuizService, "get_or_generate", return_value=questions()),
    ):
        preferences.return_value.categories_for_date.return_value = {"Science"}
        result = get_today_quiz(db=Mock(), user=Mock())
        assert [item.id for item in result] == [101, 102]
        assert all(item.correct_answer is None and item.explanation is None for item in result)


def test_quiz_scores_integer_ids_and_returns_explanations():
    db = Mock()
    user = Mock()
    payload = QuizSubmissionRequest(quiz_date="2026-01-01", answers={"101": " a ", "102": "c"})
    with (
        patch(f"{MODULE}.resolve_user", return_value=user),
        patch(f"{MODULE}.load_local_catalog", return_value=[]),
        patch(f"{MODULE}.DailyGenerationService"),
        patch.object(QuizService, "get_or_generate", return_value=questions()),
        patch(f"{MODULE}.Repository") as repository,
        patch(f"{MODULE}.ProgressService") as progress,
    ):
        repository.return_value.quiz_attempt_for_date.return_value = None
        result = submit_quiz(payload, db=db, user=user)
        assert result.score == 1
        assert result.total_questions == 2
        assert result.correct_answers == [True, False]
        assert [item.question_id for item in result.feedback] == [101, 102]
        assert result.feedback[1].correct_answer == "B"
        assert result.feedback[1].explanation == "Second explanation"
        assert result.feedback[1].correct is False
        progress.return_value.record_quiz.assert_called_once_with(user, 1, 2)
        repository.return_value.quiz_attempt_for_date.assert_called_once()
        db.commit.assert_called_once()


def test_repeat_quiz_submission_does_not_record_progress_again():
    db = Mock()
    user = Mock()
    payload = QuizSubmissionRequest(quiz_date="2026-01-01", answers={"101": "A"})
    with (
        patch(f"{MODULE}.resolve_user", return_value=user),
        patch(f"{MODULE}.load_local_catalog", return_value=[]),
        patch(f"{MODULE}.DailyGenerationService"),
        patch.object(QuizService, "get_or_generate", return_value=questions()),
        patch(f"{MODULE}.Repository") as repository,
        patch(f"{MODULE}.ProgressService") as progress,
    ):
        repository.return_value.quiz_attempt_for_date.return_value = Mock()
        result = submit_quiz(payload, db=db, user=user)
        assert result.score == 1
        repository.return_value.create_quiz_attempt.assert_not_called()
        repository.return_value.list_quiz_attempts.assert_not_called()
        progress.return_value.record_quiz.assert_not_called()
