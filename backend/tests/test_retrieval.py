from fastapi.testclient import TestClient
from app.services import retrieval


class TinyFakeEmbeddingModel:
    """Deterministic test double; avoids network/model downloads in CI."""
    def embed(self, texts):
        for text in texts:
            lowered = text.lower()
            yield [1.0, 0.0] if ("refund" in lowered or "billing" in lowered) else [0.0, 1.0]
    def query_embed(self, query):
        lowered = query.lower()
        yield [1.0, 0.0] if ("refund" in lowered or "billing" in lowered) else [0.0, 1.0]


def upload(auth_context, text, filename):
    return auth_context["client"].post(
        "/api/v1/knowledge/sources", headers=auth_context["headers"],
        files={"file": (filename, text.encode(), "text/plain")},
    )


def test_index_search_and_tenant_isolation(auth_context, monkeypatch):
    client = auth_context["client"]
    monkeypatch.setattr(retrieval, "get_embedding_model", lambda: TinyFakeEmbeddingModel())
    monkeypatch.setattr(retrieval, "configured_model_name", lambda: "test-embedding-v1")
    assert upload(auth_context, "Refunds are processed within five business days.", "refunds.txt").status_code == 201
    assert upload(auth_context, "Password reset instructions are available in account settings.", "account.txt").status_code == 201

    indexed = client.post("/api/v1/knowledge/index", headers=auth_context["headers"])
    assert indexed.status_code == 200 and indexed.json()["indexed"] == 2
    again = client.post("/api/v1/knowledge/index", headers=auth_context["headers"])
    assert again.json()["indexed"] == 0 and again.json()["already_indexed"] == 2

    result = client.post(
        "/api/v1/knowledge/search", headers=auth_context["headers"],
        json={"query":"How long do billing refunds take?","top_k":1,"strategy":"semantic"},
    )
    assert result.status_code == 200
    assert len(result.json()["results"]) == 1
    assert "Refunds" in result.json()["results"][0]["text"]

    # A supplied tenant_id query parameter cannot change the verified tenant scope.
    other_tenant = client.post(
        "/api/v1/knowledge/search", params={"tenant_id":"not-the-authenticated-tenant"},
        headers=auth_context["headers"],
        json={"query":"How long do billing refunds take?","top_k":5,"strategy":"lexical"},
    )
    assert other_tenant.status_code == 200
    assert len(other_tenant.json()["results"]) == 2


def test_lexical_search_and_hybrid_fusion(auth_context, monkeypatch):
    client = auth_context["client"]
    monkeypatch.setattr(retrieval, "get_embedding_model", lambda: TinyFakeEmbeddingModel())
    monkeypatch.setattr(retrieval, "configured_model_name", lambda: "test-hybrid-v1")
    upload(auth_context, "Invoice PDF downloads are available in the billing history page.", "invoice.txt")
    upload(auth_context, "Refunds are processed within five business days.", "refund.txt")

    lexical = client.post(
        "/api/v1/knowledge/search", headers=auth_context["headers"],
        json={"query":"billing history invoice PDF","top_k":2,"strategy":"lexical"},
    )
    assert lexical.status_code == 200
    assert "invoice" in lexical.json()["results"][0]["text"].lower()
    assert lexical.json()["results"][0]["lexical_score"] > 0

    client.post("/api/v1/knowledge/index", headers=auth_context["headers"])
    hybrid = client.post(
        "/api/v1/knowledge/search", headers=auth_context["headers"],
        json={"query":"billing history invoice PDF","top_k":2,"strategy":"hybrid"},
    )
    assert hybrid.status_code == 200
    assert hybrid.json()["strategy"] == "hybrid"
    assert hybrid.json()["results"][0]["retrieval_score"] > 0


def test_search_rejects_invalid_top_k_and_strategy(auth_context):
    client = auth_context["client"]
    bad_k = client.post("/api/v1/knowledge/search", headers=auth_context["headers"], json={"query":"billing","top_k":21})
    assert bad_k.status_code == 422
    bad_strategy = client.post("/api/v1/knowledge/search", headers=auth_context["headers"], json={"query":"billing","strategy":"magic"})
    assert bad_strategy.status_code == 422


def test_unauthenticated_index_and_search_are_rejected(client):
    assert client.post("/api/v1/knowledge/index").status_code == 401
    assert client.post("/api/v1/knowledge/search", json={"query":"hello"}).status_code == 401
