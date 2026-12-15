import pytest
from fastapi import HTTPException

from backend.app.api.routes.discoveries import get_discovery_or_date


@pytest.mark.parametrize("key", ["0", "-1", str(2**63), "9" * 100])
def test_out_of_range_id(key):
    with pytest.raises(HTTPException) as exc:
        get_discovery_or_date(key, db=None)
    assert exc.value.status_code == 404
