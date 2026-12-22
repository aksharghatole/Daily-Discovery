import asyncio

import pytest
from fastapi import HTTPException, Request

from backend.app.api.dependencies.auth import bearer_scheme


def request_with_header(value=None):
    headers = [] if value is None else [(b"authorization", value.encode())]
    return Request({"type": "http", "headers": headers})


@pytest.mark.parametrize("value", ["", "Basic abc", "Bearer", "Bearer "])
def test_malformed_explicit_header_is_rejected(value):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bearer_scheme(request_with_header(value)))
    assert exc.value.status_code == 401


def test_absent_header_remains_optional():
    assert asyncio.run(bearer_scheme(request_with_header())) is None


def test_bearer_token_is_forwarded_for_validation():
    credentials = asyncio.run(bearer_scheme(request_with_header("Bearer example")))
    assert credentials.credentials == "example"
