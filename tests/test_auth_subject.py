import pytest
from fastapi import HTTPException

from backend.app.api.dependencies.auth import parse_user_subject


@pytest.mark.parametrize("subject", [None, True, 1, "0", "-1", "+1", "01", " 1", "١", "1" * 100, str(2**63)])
def test_invalid_subject(subject):
    with pytest.raises(HTTPException) as exc:
        parse_user_subject(subject)
    assert exc.value.status_code == 401


@pytest.mark.parametrize("value", [1, 42, 2**63 - 1])
def test_valid_subject(value):
    assert parse_user_subject(str(value)) == value
