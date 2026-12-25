from datetime import datetime, timedelta, timezone

import jwt
import importlib
import os
import pytest
from pathlib import Path

from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "test_auth.sqlite3"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

import database.db as database_module
import backend.app.dependencies.database as database_dependency_module
import backend.app.main as app_module
from database.models import (
    LearningHistory,
    QuizAttempt,
    SpacedReview,
    User,
    UserDiscovery,
    UserProgress,
    UserSession,
)
from services.daily_generation_service import application_date

importlib.reload(database_module)
importlib.reload(app_module)

app = app_module.app

client = TestClient(app)


def _register(email: str, password: str = "StrongPass1", display_name: str = "Test User"):
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "display_name": display_name},
    )
    return response


def test_register_login_and_me():
    email = "alice.auth@example.com"
    password = "StrongPass1"

    response = _register(email, password, "Alice")
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["user"]["email"] == email

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]

    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200, me.text
    assert me.json()["email"] == email

    unauthorized = client.get("/api/auth/me")
    assert unauthorized.status_code == 401


def test_duplicate_email_and_weak_password_are_rejected():
    email = "bob.auth@example.com"
    first = _register(email, "StrongPass1", "Bob")
    assert first.status_code == 201

    second = _register(email, "StrongPass1", "Another Bob")
    assert second.status_code == 409

    weak = _register("weak.auth@example.com", "weak", "Weak User")
    assert weak.status_code == 422


def test_refresh_rejects_a_signed_token_with_a_malformed_subject(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    secret = "hosted-test-secret-that-is-long-enough-123"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": "not-a-user-id",
            "exp": now + timedelta(minutes=5),
            "iat": now,
            "type": "refresh",
        },
        secret,
        algorithm="HS256",
    )

    response = client.post("/api/auth/refresh", json={"refresh_token": token})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token payload"


def test_change_password_and_logout():
    email = "charlie.auth@example.com"
    password = "StrongPass1"
    register = _register(email, password, "Charlie")
    assert register.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    token = login.json()["access_token"]
    refresh = login.json()["refresh_token"]

    changed = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": password, "new_password": "EvenStronger2"},
    )
    assert changed.status_code == 200, changed.text

    # Password changes revoke every refresh session, not only the current
    # device. A previously issued refresh token must not rotate afterward.
    rejected_refresh = client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh},
    )
    assert rejected_refresh.status_code == 401

    logout = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
        json={"refresh_token": refresh},
    )
    assert logout.status_code == 200


def test_logout_revokes_the_callers_refresh_token():
    email = "logout.own-session@example.com"
    registration = _register(email)
    assert registration.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass1"},
    )
    assert login.status_code == 200, login.text
    access_token = login.json()["access_token"]
    refresh_token = login.json()["refresh_token"]

    logout = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"refresh_token": refresh_token},
    )
    assert logout.status_code == 200, logout.text

    rejected_refresh = client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert rejected_refresh.status_code == 401
    assert rejected_refresh.json()["detail"] == "Refresh token is not active"


def test_authenticated_users_do_not_share_favorites_or_history():
    alice_email = "alice.isolation@example.com"
    bob_email = "bob.isolation@example.com"
    a = _register(alice_email, "StrongPass1", "Alice")
    b = _register(bob_email, "StrongPass1", "Bob")
    assert a.status_code == 201
    assert b.status_code == 201

    a_login = client.post(
        "/api/auth/login",
        json={"email": alice_email, "password": "StrongPass1"},
    )
    b_login = client.post(
        "/api/auth/login",
        json={"email": bob_email, "password": "StrongPass1"},
    )
    a_headers = {"Authorization": f"Bearer {a_login.json()['access_token']}"}
    b_headers = {"Authorization": f"Bearer {b_login.json()['access_token']}"}

    discovery = client.get("/api/discoveries/today").json()[0]
    favorite = client.post(
        f"/api/discoveries/{discovery['id']}/favorite",
        headers=a_headers,
    )
    assert favorite.status_code == 200

    a_favorites = client.get("/api/favorites", headers=a_headers)
    b_favorites = client.get("/api/favorites", headers=b_headers)
    assert a_favorites.status_code == 200
    assert b_favorites.status_code == 200
    assert a_favorites.json()["total"] >= 1
    assert b_favorites.json()["total"] == 0

    a_history = client.get("/api/history", headers=a_headers)
    b_history = client.get("/api/history", headers=b_headers)
    assert a_history.status_code == 200
    assert b_history.status_code == 200
    assert a_history.json()["total"] >= 1
    assert b_history.json()["total"] == 0


def test_hosted_mode_requires_authentication_for_local_compatibility_routes(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")
    response = client.get("/api/settings")
    assert response.status_code == 401


def test_local_mode_preserves_anonymous_compatibility(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    response = client.get("/api/settings")
    assert response.status_code == 200


def test_hosted_settings_reject_anonymous_read_and_write_without_touching_local_profiles(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")

    db = database_module.SessionLocal()
    try:
        before = [
            (user.id, user.email, user.timezone, user.daily_notification_enabled)
            for user in db.query(User).order_by(User.id).all()
        ]
    finally:
        db.close()

    get_response = client.get("/api/settings")
    put_response = client.put(
        "/api/settings",
        json={
            "theme": "dark",
            "enabled_categories": ["Word"],
            "timezone": "UTC",
            "daily_notification_enabled": True,
        },
    )

    assert get_response.status_code == 401
    assert put_response.status_code == 401

    db = database_module.SessionLocal()
    try:
        after = [
            (user.id, user.email, user.timezone, user.daily_notification_enabled)
            for user in db.query(User).order_by(User.id).all()
        ]
    finally:
        db.close()
    assert after == before


def test_hosted_mode_rejects_a_signed_token_with_a_malformed_subject(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    secret = "hosted-test-secret-that-is-long-enough-123"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": "not-a-user-id",
            "exp": now + timedelta(minutes=5),
            "iat": now,
            "type": "access",
        },
        secret,
        algorithm="HS256",
    )
    response = client.get("/api/settings", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token payload"

def test_hosted_mode_requires_auth_for_user_owned_read_and_write_routes(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")

    user_owned_requests = [
        ("GET", "/api/settings", {}),
        (
            "PUT",
            "/api/settings",
            {
                "json": {
                    "theme": "dark",
                    "enabled_categories": ["Word"],
                    "timezone": "UTC",
                    "daily_notification_enabled": True,
                }
            },
        ),
        ("GET", "/api/discoveries/today", {}),
        ("POST", "/api/discoveries/1/favorite", {}),
        ("DELETE", "/api/discoveries/1/favorite", {}),
        ("GET", "/api/favorites", {}),
        ("GET", "/api/history", {}),
        ("GET", "/api/quiz/today", {}),
        (
            "POST",
            "/api/quiz/submit",
            {"json": {"quiz_date": "2026-09-09", "answers": {}}},
        ),
        ("GET", "/api/statistics", {}),
        ("GET", "/api/statistics/weekly", {}),
        ("GET", "/api/recommendations", {}),
    ]
    def user_snapshot():
        # Include every user-owned record, not only the user row: an anonymous
        # request must not mutate an existing local profile's learning state.
        models = (
            User,
            UserSession,
            UserDiscovery,
            LearningHistory,
            QuizAttempt,
            UserProgress,
            SpacedReview,
        )
        db = database_module.SessionLocal()
        try:
            return {
                model.__tablename__: [
                    tuple(getattr(row, column.name) for column in model.__table__.columns)
                    for row in db.query(model).order_by(model.id).all()
                ]
                for model in models
            }
        finally:
            db.close()

    before = user_snapshot()
    for method, path, kwargs in user_owned_requests:
        response = client.request(method, path, **kwargs)
        assert response.status_code == 401, f"{method} {path}: {response.status_code} {response.text}"

    # Invalid credentials must fail closed too; they must never select the
    # local compatibility profile or create user-owned state.
    for headers in (
        {"Authorization": "Basic not-a-bearer"},
        {"Authorization": "Bearer invalid-token"},
    ):
        response = client.get("/api/settings", headers=headers)
        assert response.status_code == 401, response.text

    assert user_snapshot() == before


def test_hosted_mode_requires_auth_for_account_management_routes(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")

    requests = [
        ("GET", "/api/auth/me", {}),
        (
            "POST",
            "/api/auth/change-password",
            {"json": {"current_password": "StrongPass1", "new_password": "EvenStronger2"}},
        ),
        (
            "POST",
            "/api/auth/logout",
            {"json": {"refresh_token": "invalid-refresh-token"}},
        ),
    ]
    for method, path, kwargs in requests:
        response = client.request(method, path, **kwargs)
        assert response.status_code == 401, f"{method} {path}: {response.status_code} {response.text}"

def test_refresh_rejects_an_inactive_account():
    email = "inactive.refresh@example.com"
    register = _register(email)
    assert register.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass1"},
    )
    refresh_token = login.json()["refresh_token"]

    db = database_module.SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).one()
        user.is_active = False
        db.commit()
    finally:
        db.close()

    response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "User is not active"



def test_login_rejects_an_inactive_account_without_creating_a_session():
    email = "inactive.login@example.com"
    register = _register(email)
    assert register.status_code == 201

    db = database_module.SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).one()
        user.is_active = False
        db.commit()
        sessions_before = (
            db.query(UserSession).filter(UserSession.user_id == user.id).count()
        )
    finally:
        db.close()

    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass1"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"

    db = database_module.SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).one()
        sessions_after = (
            db.query(UserSession).filter(UserSession.user_id == user.id).count()
        )
        assert sessions_after == sessions_before
        assert user.last_login_at is None
    finally:
        db.close()

def test_authenticated_users_do_not_share_quiz_attempts_or_progress():
    alice_email = "alice.quiz-isolation@example.com"
    bob_email = "bob.quiz-isolation@example.com"
    alice = _register(alice_email, "StrongPass1", "Alice")
    bob = _register(bob_email, "StrongPass1", "Bob")
    assert alice.status_code == 201
    assert bob.status_code == 201

    alice_login = client.post(
        "/api/auth/login",
        json={"email": alice_email, "password": "StrongPass1"},
    )
    bob_login = client.post(
        "/api/auth/login",
        json={"email": bob_email, "password": "StrongPass1"},
    )
    assert alice_login.status_code == 200
    assert bob_login.status_code == 200
    alice_headers = {"Authorization": f"Bearer {alice_login.json()['access_token']}"}
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    submission = client.post(
        "/api/quiz/submit",
        headers=alice_headers,
        json={"quiz_date": application_date().isoformat(), "answers": {}},
    )
    assert submission.status_code == 200, submission.text

    alice_stats = client.get("/api/statistics", headers=alice_headers)
    bob_stats = client.get("/api/statistics", headers=bob_headers)
    assert alice_stats.status_code == 200
    assert bob_stats.status_code == 200
    assert alice_stats.json()["quiz_attempts"] == 1
    assert alice_stats.json()["xp"] == 25
    assert bob_stats.json()["quiz_attempts"] == 0
    assert bob_stats.json()["xp"] == 0



@pytest.mark.parametrize("subject", ["01", "+1", "0", "١", "9223372036854775808"])
def test_refresh_rejects_noncanonical_user_subjects(monkeypatch, subject):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    secret = "hosted-test-secret-that-is-long-enough-123"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": subject,
            "exp": now + timedelta(minutes=5),
            "iat": now,
            "type": "refresh",
        },
        secret,
        algorithm="HS256",
    )

    response = client.post("/api/auth/refresh", json={"refresh_token": token})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token payload"


def test_authenticated_users_do_not_share_settings(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")

    alice_email = "alice.settings-isolation@example.com"
    bob_email = "bob.settings-isolation@example.com"
    assert _register(alice_email).status_code == 201
    assert _register(bob_email).status_code == 201

    alice_login = client.post("/api/auth/login", json={"email": alice_email, "password": "StrongPass1"})
    bob_login = client.post("/api/auth/login", json={"email": bob_email, "password": "StrongPass1"})
    assert alice_login.status_code == 200
    assert bob_login.status_code == 200
    alice_headers = {"Authorization": f"Bearer {alice_login.json()['access_token']}"}
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    update = client.put(
        "/api/settings",
        headers=alice_headers,
        json={
            "theme": "Culture",
            "enabled_categories": ["Word"],
            "timezone": "Europe/London",
            "daily_notification_enabled": True,
        },
    )
    assert update.status_code == 200, update.text

    alice_settings = client.get("/api/settings", headers=alice_headers)
    bob_settings = client.get("/api/settings", headers=bob_headers)
    assert alice_settings.status_code == 200
    assert alice_settings.json()["theme"] == "Culture"
    assert alice_settings.json()["timezone"] == "Europe/London"
    assert alice_settings.json()["daily_notification_enabled"] is True
    assert bob_settings.status_code == 200
    assert bob_settings.json()["theme"] == "Completely Random"
    assert bob_settings.json()["timezone"] == "UTC"
    assert bob_settings.json()["daily_notification_enabled"] is False


@pytest.mark.parametrize(
    ("token_type", "expires_delta"),
    [
        ("refresh", timedelta(minutes=5)),
        ("access", timedelta(minutes=-5)),
    ],
)
def test_hosted_personal_route_rejects_wrong_type_and_expired_tokens(
    monkeypatch, token_type, expires_delta
):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    secret = "hosted-test-secret-that-is-long-enough-123"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": "1",
            "exp": now + expires_delta,
            "iat": now - timedelta(minutes=10),
            "type": token_type,
        },
        secret,
        algorithm="HS256",
    )

    response = client.get(
        "/api/settings", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401


def test_public_discovery_reads_do_not_create_or_mutate_anonymous_user_state(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")

    def user_state_snapshot():
        # Public catalog endpoints must not create a local profile or alter
        # any existing user's learning state as a side effect.
        models = (
            User,
            UserSession,
            UserDiscovery,
            LearningHistory,
            QuizAttempt,
            UserProgress,
            SpacedReview,
        )
        db = database_module.SessionLocal()
        try:
            return {
                model.__tablename__: [
                    tuple(getattr(row, column.name) for column in model.__table__.columns)
                    for row in db.query(model).order_by(model.id).all()
                ]
                for model in models
            }
        finally:
            db.close()

    before = user_state_snapshot()

    listing = client.get("/api/discoveries?limit=1")
    status = client.get("/api/generation/status")
    search = client.get("/api/search?q=discovery")
    assert listing.status_code == 200, listing.text
    assert status.status_code == 200, status.text
    assert search.status_code == 200, search.text

    items = listing.json()["items"]
    if items:
        detail = client.get(f"/api/discoveries/{items[0]['id']}")
        assert detail.status_code == 200, detail.text
        by_date = client.get(f"/api/discoveries/{items[0]['date']}")
        assert by_date.status_code == 200, by_date.text

    assert user_state_snapshot() == before


def test_hosted_recommendations_and_weekly_recap_are_profile_scoped(monkeypatch):
    from services.daily_generation_service import application_date
    from database.repository import Repository

    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")

    alice_email = "alice.personalization-isolation@example.com"
    bob_email = "bob.personalization-isolation@example.com"
    assert _register(alice_email).status_code == 201
    assert _register(bob_email).status_code == 201
    alice_login = client.post("/api/auth/login", json={"email": alice_email, "password": "StrongPass1"})
    bob_login = client.post("/api/auth/login", json={"email": bob_email, "password": "StrongPass1"})
    assert alice_login.status_code == bob_login.status_code == 200
    alice_headers = {"Authorization": f"Bearer {alice_login.json()['access_token']}"}
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    db = database_module.SessionLocal()
    try:
        repo = Repository(db)
        alice = repo.get_user_by_email(alice_email)
        bob = repo.get_user_by_email(bob_email)
        science = repo.get_or_create_category("Science")
        history = repo.get_or_create_category("History")
        today = application_date()
        alice_favorite = repo.create_discovery(today, science, "Alice science favorite", "Science")
        bob_favorite = repo.create_discovery(today, history, "Bob history favorite", "History")
        repo.create_discovery(today, science, "Unseen science", "Science")
        repo.create_discovery(today, history, "Unseen history", "History")
        repo.set_favorite(alice, alice_favorite, True)
        repo.set_favorite(bob, bob_favorite, True)
        db.commit()
    finally:
        db.close()

    alice_recommendations = client.get("/api/recommendations", headers=alice_headers)
    bob_recommendations = client.get("/api/recommendations", headers=bob_headers)
    assert alice_recommendations.status_code == bob_recommendations.status_code == 200
    assert alice_recommendations.json()[0]["reason"] == "Because you enjoy Science"
    assert bob_recommendations.json()[0]["reason"] == "Because you enjoy History"

    alice_recap = client.get("/api/statistics/weekly", headers=alice_headers)
    bob_recap = client.get("/api/statistics/weekly", headers=bob_headers)
    assert alice_recap.status_code == bob_recap.status_code == 200
    assert alice_recap.json()["discoveries_viewed"] == 1
    assert alice_recap.json()["favorite_topics"] == {"Science": 1}
    assert bob_recap.json()["discoveries_viewed"] == 1
    assert bob_recap.json()["favorite_topics"] == {"History": 1}

def test_logout_cannot_revoke_another_users_refresh_session():
    alice_email = "alice.logout-isolation@example.com"
    bob_email = "bob.logout-isolation@example.com"
    assert _register(alice_email).status_code == 201
    assert _register(bob_email).status_code == 201

    alice_login = client.post(
        "/api/auth/login",
        json={"email": alice_email, "password": "StrongPass1"},
    )
    bob_login = client.post(
        "/api/auth/login",
        json={"email": bob_email, "password": "StrongPass1"},
    )
    assert alice_login.status_code == bob_login.status_code == 200

    alice_access = alice_login.json()["access_token"]
    bob_refresh = bob_login.json()["refresh_token"]
    logout = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {alice_access}"},
        json={"refresh_token": bob_refresh},
    )
    assert logout.status_code == 200

    # A refresh token supplied by another account must not be revoked by
    # the authenticated caller's logout request.
    bob_refresh_response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": bob_refresh},
    )
    assert bob_refresh_response.status_code == 200, bob_refresh_response.text



def test_hosted_shared_discovery_reads_remain_public_without_personal_side_effects(monkeypatch):
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.test")
    monkeypatch.setenv("JWT_SECRET_KEY", "hosted-test-secret-that-is-long-enough-123")

    user_owned_models = (
        User,
        UserSession,
        UserDiscovery,
        LearningHistory,
        QuizAttempt,
        UserProgress,
        SpacedReview,
    )

    def snapshot():
        db = database_module.SessionLocal()
        try:
            return {
                model.__tablename__: [
                    tuple(getattr(row, column.name) for column in model.__table__.columns)
                    for row in db.query(model).order_by(model.id).all()
                ]
                for model in user_owned_models
            }
        finally:
            db.close()

    before = snapshot()

    listing = client.get("/api/discoveries?limit=1")
    status_response = client.get("/api/generation/status")
    assert listing.status_code == 200, listing.text
    assert status_response.status_code == 200, status_response.text

    items = listing.json()["items"]
    if items:
        detail = client.get(f"/api/discoveries/{items[0]['id']}")
        assert detail.status_code == 200, detail.text
        assert detail.json()["id"] == items[0]["id"]

    assert snapshot() == before



def test_refresh_rejects_a_database_expired_session_even_when_jwt_is_valid():
    email = "expired.session@example.com"
    registration = _register(email)
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass1"},
    )
    assert login.status_code == 200, login.text
    refresh_token = login.json()["refresh_token"]
    assert registration.json()["refresh_token"] != refresh_token

    # Use the same session factory as the API dependency so the test mutates
    # the exact database observed by the refresh endpoint.
    db = database_dependency_module.create_session_local()()
    try:
        user = db.query(User).filter(User.email == email).one()
        # Expire every persisted session for this synthetic account. The
        # test database may survive repeated runs, so do not assume insertion
        # order or attempt to verify unrelated historical token hashes.
        sessions = db.query(UserSession).filter(UserSession.user_id == user.id).all()
        assert sessions
        expired_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        for session in sessions:
            session.expires_at = expired_at
        db.commit()
        session_count = len(sessions)
    finally:
        db.close()

    response = client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh_token},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh token is not active"
    db = database_dependency_module.create_session_local()()
    try:
        user = db.query(User).filter(User.email == email).one()
        assert db.query(UserSession).filter(UserSession.user_id == user.id).count() == session_count
    finally:
        db.close()
