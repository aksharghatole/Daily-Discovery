from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

from services.quiz_service import MAX_OPTION_LENGTH, QuizService


def test_long_content_is_bounded_and_truncated_duplicates_are_removed():
    service = QuizService(Mock())
    service.repository = Mock()
    service.repository.list_quizzes.return_value = []
    service._to_question = lambda quiz: quiz
    prefix = "長" * MAX_OPTION_LENGTH
    discoveries = [
        SimpleNamespace(title="First", content=prefix + "first"),
        SimpleNamespace(title="Second", content=prefix + "second"),
        SimpleNamespace(title="Third", content="Short option"),
    ]
    service.get_or_generate(date(2026, 1, 1), discoveries)
    for discovery, call in zip(discoveries, service.repository.create_quiz.call_args_list):
        options, answer, explanation = call.args[3:6]
        assert len(set(options)) == 4
        assert all(len(option) <= MAX_OPTION_LENGTH for option in options)
        expected = discovery.content
        if len(expected) > MAX_OPTION_LENGTH:
            expected = expected[:MAX_OPTION_LENGTH - 1] + "…"
        assert options["ABCD".index(answer)] == expected
        assert explanation == discovery.content
