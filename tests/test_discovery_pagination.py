from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.models import Discovery
from database.repository import Repository


def test_filtered_pages():
    engine = create_engine("sqlite://")
    Discovery.metadata.create_all(engine)
    with Session(engine) as db:
        repo = Repository(db)
        science = repo.get_or_create_category("Science")
        history = repo.get_or_create_category("History")
        day = date(2026, 1, 1)
        first = repo.create_discovery(day, science, "First", "Content")
        second = repo.create_discovery(day, science, "Second", "Content")
        repo.create_discovery(day, history, "Third", "Content")
        repo.create_discovery(date(2026, 1, 2), science, "Fourth", "Content")
        for offset, expected in [(0, [second.id]), (1, [first.id]), (2, [])]:
            items, total = repo.page_discoveries(
                discovery_date=day, category_name="Science", limit=1, offset=offset
            )
            assert total == 2
            assert [item.id for item in items] == expected
    engine.dispose()
