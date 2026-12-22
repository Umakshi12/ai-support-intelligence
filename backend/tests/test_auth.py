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
