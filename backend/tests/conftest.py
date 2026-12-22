import uuid
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.rate_limit import reset_rate_limit_state
from app.services.ticket_store import clear_tickets


@pytest.fixture(autouse=True)
def isolate_process_local_rate_limits():
    # TestClient uses a stable in-process peer address, so clear buckets between tests.
    reset_rate_limit_state()


@pytest.fixture()
def client(monkeypatch):
    clear_tickets()
    monkeypatch.setenv("AUTH_BOOTSTRAP_TOKEN", "test-bootstrap-secret-value")
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-signing-secret-with-more-than-32-characters")
    return TestClient(app)


@pytest.fixture()
def auth_context(client):
    tenant_id = "test-tenant-" + uuid.uuid4().hex
    email = "user-" + uuid.uuid4().hex + "@example.com"
    created = client.post("/api/v1/auth/bootstrap", json={
        "bootstrap_token": "test-bootstrap-secret-value",
        "tenant_id": tenant_id,
        "email": email,
        "password": "test-password-long-enough",
        "role": "admin",
    })
    assert created.status_code == 201, created.text
    login = client.post("/api/v1/auth/login", json={
        "email": email, "password": "test-password-long-enough"
    })
    assert login.status_code == 200, login.text
    return {
        "client": client,
        "tenant_id": tenant_id,
        "headers": {"Authorization": "Bearer " + login.json()["access_token"]},
    }
