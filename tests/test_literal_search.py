from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.db import Base
from database.models import Category, Discovery
from services.search_service import SearchService


def test_search_treats_like_metacharacters_as_literal_text():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            category = Category(name="Science")
            titles = ["100% pure", "1000 pure", "A_B", "AXB", "Wow! Signal"]
            for title in titles:
                session.add(Discovery(date=date(2026, 1, 1), category=category,
                                      title=title, normalized_title=title.lower(),
                                      content="Example"))
            session.commit()
            service = SearchService(session)
            for query, expected in [("100%", "100% pure"), ("a_b", "A_B"), ("!", "Wow! Signal")]:
                assert [item.discovery.title for item in service.search(query)] == [expected]
            assert len(service.search("Pure")) == 2
    finally:
        engine.dispose()
