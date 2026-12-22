from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.services import answer_generation, retrieval

client = TestClient(app)


class TinyFakeEmbeddingModel:
    def embed(self, texts):
        for _ in texts:
            yield [1.0, 0.0]

    def query_embed(self, query):
        yield [1.0, 0.0]


class SupportedProvider:
    provider_name = "test-provider"
    model_name = "test-model"

    def generate(self, query, evidence):
        return {
            "answer": "Refunds are processed within five business days.",
            "evidence_status": "supported",
            "citations": [evidence[0]["chunk_id"]],
            "escalation_reason": None,
        }


class FabricatedCitationProvider:
    provider_name = "test-provider"
    model_name = "test-model"

    def generate(self, query, evidence):
        return {
            "answer": "The product supports this feature.",
            "evidence_status": "supported",
            "citations": ["not-a-retrieved-chunk"],
            "escalation_reason": None,
        }


class MustNotRunProvider:
    provider_name = "test-provider"
    model_name = "test-model"

    def generate(self, query, evidence):
        raise AssertionError("Provider must not run without retrieved evidence.")


def upload(tenant_id, text, filename="policy.txt"):
    return client.post(
        "/api/v1/knowledge/sources",
        data={"tenant_id": tenant_id},
        files={"file": (filename, text.encode(), "text/plain")},
    )


def test_supported_draft_contains_only_retrieved_citations(monkeypatch):
    monkeypatch.setattr(retrieval, "get_embedding_model", lambda: TinyFakeEmbeddingModel())
    monkeypatch.setattr(retrieval, "configured_model_name", lambda: "answer-test-v1")
    monkeypatch.setattr(answer_generation, "get_generation_provider", lambda: SupportedProvider())
    tenant = "draft-" + str(uuid4())

    uploaded = upload(tenant, "Refunds are processed within five business days.")
    assert uploaded.status_code == 201
    assert client.post("/api/v1/knowledge/index", params={"tenant_id": tenant}).status_code == 200

    response = client.post(
        "/api/v1/knowledge/draft",
        params={"tenant_id": tenant},
        json={"query": "How long do refunds take?", "strategy": "semantic"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["evidence_status"] == "supported"
    assert body["answer"] == "Refunds are processed within five business days."
    assert len(body["citations"]) == 1
    assert body["citations"][0]["chunk_id"]
    assert body["citations"][0]["char_start"] == 0
    assert body["review_status"] == "pending_review"
    assert body["send_allowed"] is False
    assert body["escalation_required"] is False


def test_fabricated_citation_fails_closed(monkeypatch):
    monkeypatch.setattr(retrieval, "get_embedding_model", lambda: TinyFakeEmbeddingModel())
    monkeypatch.setattr(retrieval, "configured_model_name", lambda: "answer-fake-citation-v1")
    monkeypatch.setattr(answer_generation, "get_generation_provider", lambda: FabricatedCitationProvider())
    tenant = "draft-fake-" + str(uuid4())

    upload(tenant, "Refunds are processed within five business days.")
    client.post("/api/v1/knowledge/index", params={"tenant_id": tenant})

    response = client.post(
        "/api/v1/knowledge/draft",
        params={"tenant_id": tenant},
        json={"query": "Does the product support PDF export?", "strategy": "semantic"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["evidence_status"] == "insufficient"
    assert body["citations"] == []
    assert body["escalation_required"] is True
    assert body["send_allowed"] is False
    assert "not retrieved" in body["escalation_reason"]


def test_empty_retrieval_abstains_without_calling_provider(monkeypatch):
    monkeypatch.setattr(answer_generation, "get_generation_provider", lambda: MustNotRunProvider())
    tenant = "draft-empty-" + str(uuid4())

    response = client.post(
        "/api/v1/knowledge/draft",
        params={"tenant_id": tenant},
        json={"query": "How do I export chat transcripts?", "strategy": "lexical"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["evidence_status"] == "insufficient"
    assert body["citations"] == []
    assert body["escalation_required"] is True
    assert body["retrieved_chunk_count"] == 0
    assert body["send_allowed"] is False
