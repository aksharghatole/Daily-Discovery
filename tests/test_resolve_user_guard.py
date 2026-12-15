from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException

from backend.app.api.dependencies import auth


def test_hosted_resolve_user_rejects_missing_user(monkeypatch):
    monkeypatch.setattr(auth, '_settings', lambda: SimpleNamespace(app_mode='hosted'))
    db = Mock()
    with patch('database.repository.Repository') as repository:
        with pytest.raises(HTTPException) as exc:
            auth.resolve_user(db, None)
        assert exc.value.status_code == 401
        repository.assert_not_called()


def test_local_resolve_user_preserves_fallback(monkeypatch):
    monkeypatch.setattr(auth, '_settings', lambda: SimpleNamespace(app_mode='local'))
    db = Mock()
    with patch('database.repository.Repository') as repository:
        assert auth.resolve_user(db, None) is repository.return_value.get_or_create_local_user.return_value
        repository.assert_called_once_with(db)


def test_hosted_resolve_user_preserves_authenticated_user(monkeypatch):
    monkeypatch.setattr(auth, '_settings', lambda: SimpleNamespace(app_mode='hosted'))
    user = Mock()
    assert auth.resolve_user(Mock(), user) is user
