from datetime import date
from unittest.mock import Mock

import pytest

from services.daily_generation_service import DailyGenerationService, GenerationError


@pytest.mark.parametrize("categories", [[], (), set()])
def test_explicit_empty_categories_do_not_generate(categories):
    session = Mock()
    service = DailyGenerationService(
        session, candidates=[Mock(category="Science")], providers={}
    )
    with pytest.raises(GenerationError, match="No discovery categories"):
        service.generate_daily_discovery(date(2026, 1, 1), categories=categories)
    session.scalar.assert_not_called()
    session.commit.assert_not_called()
