import pytest
from fastapi.testclient import TestClient
from app.core.security import hash_password, verify_password
from app.core.rate_limit import reset_rate_limit_state
from app.main import app


@pytest.fixture()
def auth_client(monkeypatch):
    reset_rate_limit_state()
    monkeypatch.setenv("AUTH_BOOTSTRAP_TOKEN", "test-bootstrap-secret-value")
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-signing-secret-with-more-than-32-characters")
    return TestClient(app)


def test_password_hashing_uses_salted_verification():
    first = hash_password("a-long-test-password"); second = hash_password("a-long-test-password")
    assert first != second
    assert verify_password("a-long-test-password", first)
    assert not verify_password("wrong-password", first)


def test_bootstrap_login_and_current_user(auth_client):
    created = auth_client.post("/api/v1/auth/bootstrap", json={"bootstrap_token":"test-bootstrap-secret-value","tenant_id":"tenant-alpha","email":"Reviewer@Example.com","password":"a-long-test-password","role":"reviewer"})
    assert created.status_code == 201
    assert created.json()["email"] == "reviewer@example.com"
    login = auth_client.post("/api/v1/auth/login", json={"email":"reviewer@example.com","password":"a-long-test-password"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = auth_client.get("/api/v1/auth/me", headers={"Authorization":"Bearer "+token})
    assert me.status_code == 200 and me.json()["tenant_id"] == "tenant-alpha"
    assert me.json()["role"] == "reviewer"


def test_bootstrap_requires_secret(auth_client):
    response = auth_client.post("/api/v1/auth/bootstrap", json={"bootstrap_token":"incorrect-bootstrap-secret","tenant_id":"tenant-beta","email":"admin@example.com","password":"a-long-test-password","role":"admin"})
    assert response.status_code == 403


def test_login_does_not_disclose_unknown_user(auth_client):
    response = auth_client.post("/api/v1/auth/login", json={"email":"missing@example.com","password":"wrong-password"})
    assert response.status_code == 401


def test_logout_revokes_only_the_presented_access_token(auth_client):
    auth_client.post("/api/v1/auth/bootstrap", json={
        "bootstrap_token": "test-bootstrap-secret-value",
        "tenant_id": "tenant-logout",
        "email": "logout@example.com",
        "password": "a-long-test-password",
        "role": "reviewer",
    })
    first = auth_client.post("/api/v1/auth/login", json={
        "email": "logout@example.com", "password": "a-long-test-password"
    })
    second = auth_client.post("/api/v1/auth/login", json={
        "email": "logout@example.com", "password": "a-long-test-password"
    })
    assert first.status_code == 200 and second.status_code == 200
    first_headers = {"Authorization": "Bearer " + first.json()["access_token"]}
    second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}

    logout = auth_client.post("/api/v1/auth/logout", headers=first_headers)
    assert logout.status_code == 200
    assert logout.json()["status"] == "logged_out"
    assert auth_client.get("/api/v1/auth/me", headers=first_headers).status_code == 401
    assert auth_client.get("/api/v1/auth/me", headers=second_headers).status_code == 200

    # Logout is intentionally not idempotent from a revoked token: the token
    # cannot authenticate a second logout attempt.
    assert auth_client.post("/api/v1/auth/logout", headers=first_headers).status_code == 401


def test_logout_all_revokes_every_session_and_allows_fresh_login(auth_client):
    created = auth_client.post("/api/v1/auth/bootstrap", json={
        "bootstrap_token": "test-bootstrap-secret-value",
        "tenant_id": "tenant-logout-all",
        "email": "logout-all@example.com",
        "password": "a-long-test-password",
        "role": "reviewer",
    })
    assert created.status_code == 201

    first = auth_client.post("/api/v1/auth/login", json={
        "email": "logout-all@example.com", "password": "a-long-test-password"
    })
    second = auth_client.post("/api/v1/auth/login", json={
        "email": "logout-all@example.com", "password": "a-long-test-password"
    })
    assert first.status_code == 200 and second.status_code == 200
    first_headers = {"Authorization": "Bearer " + first.json()["access_token"]}
    second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}

    revoked = auth_client.post("/api/v1/auth/logout-all", headers=first_headers)
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "all_sessions_revoked"
    assert auth_client.get("/api/v1/auth/me", headers=first_headers).status_code == 401
    assert auth_client.get("/api/v1/auth/me", headers=second_headers).status_code == 401

    fresh = auth_client.post("/api/v1/auth/login", json={
        "email": "logout-all@example.com", "password": "a-long-test-password"
    })
    assert fresh.status_code == 200
    fresh_headers = {"Authorization": "Bearer " + fresh.json()["access_token"]}
    assert auth_client.get("/api/v1/auth/me", headers=fresh_headers).status_code == 200


def test_password_change_requires_current_password_and_revokes_all_sessions(auth_client):
    created = auth_client.post("/api/v1/auth/bootstrap", json={
        "bootstrap_token": "test-bootstrap-secret-value",
        "tenant_id": "tenant-password-change",
        "email": "password-change@example.com",
        "password": "current-password-long",
        "role": "reviewer",
    })
    assert created.status_code == 201

    first = auth_client.post("/api/v1/auth/login", json={
        "email": "password-change@example.com", "password": "current-password-long"
    })
    second = auth_client.post("/api/v1/auth/login", json={
        "email": "password-change@example.com", "password": "current-password-long"
    })
    first_headers = {"Authorization": "Bearer " + first.json()["access_token"]}
    second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}

    wrong = auth_client.post("/api/v1/auth/change-password", headers=first_headers, json={
        "current_password": "incorrect-current-password",
        "new_password": "replacement-password-long",
    })
    assert wrong.status_code == 400

    changed = auth_client.post("/api/v1/auth/change-password", headers=first_headers, json={
        "current_password": "current-password-long",
        "new_password": "replacement-password-long",
    })
    assert changed.status_code == 200
    assert changed.json()["sessions_revoked"] is True
    assert auth_client.get("/api/v1/auth/me", headers=first_headers).status_code == 401
    assert auth_client.get("/api/v1/auth/me", headers=second_headers).status_code == 401

    old_password = auth_client.post("/api/v1/auth/login", json={
        "email": "password-change@example.com", "password": "current-password-long"
    })
    assert old_password.status_code == 401
    fresh = auth_client.post("/api/v1/auth/login", json={
        "email": "password-change@example.com", "password": "replacement-password-long"
    })
    assert fresh.status_code == 200
