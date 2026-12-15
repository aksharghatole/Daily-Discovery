from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException

from backend.app.api.dependencies.auth import resolve_user


def test_hosted_anonymous_resolution_never_accesses_database():
    db = Mock()
    with patch("backend.app.api.dependencies.auth._settings",
               return_value=SimpleNamespace(app_mode="hosted")):
        with pytest.raises(HTTPException) as error:
            resolve_user(db, None)
    assert error.value.status_code == 401
    assert db.mock_calls == []


def test_authenticated_resolution_preserves_user():
    db = Mock()
    user = Mock()
    with patch("backend.app.api.dependencies.auth._settings",
               return_value=SimpleNamespace(app_mode="hosted")):
        assert resolve_user(db, user) is user
    assert db.mock_calls == []


def test_local_resolution_preserves_legacy_profile():
    db = Mock()
    with patch("backend.app.api.dependencies.auth._settings",
               return_value=SimpleNamespace(app_mode="local")), patch(
                   "database.repository.Repository") as repository:
        assert resolve_user(db, None) is repository.return_value.get_or_create_local_user.return_value
        repository.assert_called_once_with(db)
        repository.return_value.get_or_create_local_user.assert_called_once_with()
