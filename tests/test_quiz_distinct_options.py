from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

from services.quiz_service import QuizService


def test_generated_options_are_distinct():
    service = QuizService(Mock())
    service.repository = Mock()
    service.repository.list_quizzes.return_value = []
    service._to_question = lambda quiz: quiz
    discoveries = [SimpleNamespace(title=str(i), content='Same fact') for i in range(2)]
    service.get_or_generate(date(2026, 1, 1), discoveries)
    for call in service.repository.create_quiz.call_args_list:
        options, answer = call.args[3:5]
        assert len(set(options)) == 4
        assert options['ABCD'.index(answer)] == 'Same fact'
    assert service.repository.create_quiz.call_count == 2
