from datetime import date

from sqlalchemy.orm import Session

from database.db import Base, create_engine_from_settings
from database.repository import Repository
from services.weekly_recap import weekly_recap


def test_weekly_recap_is_bounded_and_private(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    engine = create_engine_from_settings()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        repo = Repository(session)
        user = repo.create_user(email="first@example.test")
        other = repo.create_user(email="second@example.test")
        topic = repo.get_or_create_category("Science")
        item = repo.create_discovery(date(2026, 12, 14), topic, "Fact", "Example")
        repo.mark_viewed(user, item, favorite=True)
        for day in (13, 14, 14, 15, 20):
            repo.add_learning_history(user, item, "viewed", date(2026, 12, day))
        repo.add_learning_history(other, item, "viewed", date(2026, 12, 15))
        repo.create_quiz_attempt(user, date(2026, 12, 14), 3, 4)
        repo.create_quiz_attempt(other, date(2026, 12, 14), 5, 5)
        session.commit()
        result = weekly_recap(session, user, date(2026, 12, 16))
        assert result["week_start"] == date(2026, 12, 14)
        assert result["discoveries_viewed"] == 1
        assert result["active_days"] == 2
        assert result["favorite_topics"] == {"Science": 1}
        assert result["questions_answered"] == 4
        assert result["correct_answers"] == 3
        assert result["recent_discoveries"][0]["discovery_id"] == item.id
        empty = repo.create_user(email="empty@example.test")
        assert weekly_recap(session, empty, date(2026, 12, 16))["discoveries_viewed"] == 0
