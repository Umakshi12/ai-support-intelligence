from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.core.database import get_db, SessionLocal
from app.services import retrieval

client = TestClient(app)


class TinyFakeEmbeddingModel:
    """Deterministic test double; avoids network/model downloads in CI."""

    def embed(self, texts):
        for text in texts:
            lowered = text.lower()
            yield [1.0, 0.0] if ("refund" in lowered or "billing" in lowered) else [0.0, 1.0]

    def query_embed(self, query):
        lowered = query.lower()
        yield [1.0, 0.0] if ("refund" in lowered or "billing" in lowered) else [0.0, 1.0]


def upload(tenant_id, text, filename):
    return client.post(
        "/api/v1/knowledge/sources",
        data={"tenant_id": tenant_id},
        files={"file": (filename, text.encode(), "text/plain")},
    )


def test_index_search_and_tenant_isolation(monkeypatch):
    monkeypatch.setattr(retrieval, "get_embedding_model", lambda: TinyFakeEmbeddingModel())
    monkeypatch.setattr(retrieval, "configured_model_name", lambda: "test-embedding-v1")
    tenant_a = "retrieval-" + str(uuid4())
    tenant_b = "retrieval-" + str(uuid4())

    uploaded = upload(tenant_a, "Refunds are processed within five business days.", "refunds.txt")
    assert uploaded.status_code == 201
    upload(tenant_a, "Password reset instructions are available in account settings.", "account.txt")

    indexed = client.post("/api/v1/knowledge/index", params={"tenant_id": tenant_a})
    assert indexed.status_code == 200
    assert indexed.json()["indexed"] == 2

    again = client.post("/api/v1/knowledge/index", params={"tenant_id": tenant_a})
    assert again.json()["indexed"] == 0
    assert again.json()["already_indexed"] == 2

    result = client.post(
        "/api/v1/knowledge/search",
        params={"tenant_id": tenant_a},
        json={"query": "How long do billing refunds take?", "top_k": 1},
    )
    assert result.status_code == 200
    assert len(result.json()["results"]) == 1
    assert "Refunds" in result.json()["results"][0]["text"]

    other_tenant = client.post(
        "/api/v1/knowledge/search",
        params={"tenant_id": tenant_b},
        json={"query": "How long do billing refunds take?", "top_k": 5},
    )
    assert other_tenant.status_code == 200
    assert other_tenant.json()["results"] == []


def test_search_rejects_invalid_top_k():
    response = client.post(
        "/api/v1/knowledge/search",
        params={"tenant_id": "tenant"},
        json={"query": "billing", "top_k": 21},
    )
    assert response.status_code == 422
