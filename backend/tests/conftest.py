import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.ticket_store import clear_tickets


@pytest.fixture()
def client():
    clear_tickets()
    return TestClient(app)
