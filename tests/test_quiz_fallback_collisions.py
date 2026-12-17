from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

from services.quiz_service import QuizService


def test_all_fallbacks_are_valid_discovery_content():
    fallback = (
        "The collection provides no information about this topic.",
        "The topic is described only through an unanswered question.",
        "The collection contains only a list of unrelated references.",
        "None of the statements in the collection describes this topic.",
    )
    service = QuizService(Mock())
    service.repository = Mock()
    service.repository.list_quizzes.return_value = []
    service._to_question = lambda quiz: quiz
    discoveries = [SimpleNamespace(title=str(i), content=value) for i, value in enumerate(fallback)]
    service.get_or_generate(date(2026, 1, 1), discoveries)
    assert service.repository.create_quiz.call_count == len(fallback)
    for call in service.repository.create_quiz.call_args_list:
        options, answer = call.args[3:5]
        assert len(options) == len(set(options)) == 4
        assert options["ABCD".index(answer)] == call.args[1].content
