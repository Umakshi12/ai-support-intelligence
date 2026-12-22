from app.services import answer_generation, retrieval


class TinyFakeEmbeddingModel:
    def embed(self, texts):
        for _ in texts: yield [1.0, 0.0]
    def query_embed(self, query): yield [1.0, 0.0]


class SupportedProvider:
    provider_name = "test-provider"
    model_name = "test-model"
    def generate(self, query, evidence):
        return {"answer":"Refunds are processed within five business days.","evidence_status":"supported","citations":[evidence[0]["chunk_id"]],"escalation_reason":None}


class FabricatedCitationProvider:
    provider_name = "test-provider"
    model_name = "test-model"
    def generate(self, query, evidence):
        return {"answer":"The product supports this feature.","evidence_status":"supported","citations":["not-a-retrieved-chunk"],"escalation_reason":None}


class MustNotRunProvider:
    provider_name = "test-provider"
    model_name = "test-model"
    def generate(self, query, evidence):
        raise AssertionError("Provider must not run without retrieved evidence.")


def upload(auth_context, text):
    return auth_context["client"].post(
        "/api/v1/knowledge/sources", headers=auth_context["headers"],
        files={"file":("policy.txt",text.encode(),"text/plain")},
    )


def test_supported_draft_contains_only_retrieved_citations(auth_context, monkeypatch):
    client=auth_context["client"]
    monkeypatch.setattr(retrieval,"get_embedding_model",lambda:TinyFakeEmbeddingModel())
    monkeypatch.setattr(retrieval,"configured_model_name",lambda:"answer-test-v1")
    monkeypatch.setattr(answer_generation,"get_generation_provider",lambda:SupportedProvider())
    upload(auth_context,"Refunds are processed within five business days.")
    assert client.post("/api/v1/knowledge/index",headers=auth_context["headers"]).status_code==200
    response=client.post("/api/v1/knowledge/draft",headers=auth_context["headers"],json={"query":"How long do refunds take?","strategy":"semantic"})
    assert response.status_code==200
    body=response.json()
    assert body["evidence_status"]=="supported"
    assert body["answer"]=="Refunds are processed within five business days."
    assert len(body["citations"])==1 and body["citations"][0]["chunk_id"]
    assert body["citations"][0]["char_start"]==0
    assert body["review_status"]=="pending_review" and body["send_allowed"] is False
    assert body["escalation_required"] is False


def test_fabricated_citation_fails_closed(auth_context, monkeypatch):
    client=auth_context["client"]
    monkeypatch.setattr(retrieval,"get_embedding_model",lambda:TinyFakeEmbeddingModel())
    monkeypatch.setattr(retrieval,"configured_model_name",lambda:"answer-test-v1")
    monkeypatch.setattr(answer_generation,"get_generation_provider",lambda:FabricatedCitationProvider())
    upload(auth_context,"Refunds are processed within five business days.")
    client.post("/api/v1/knowledge/index",headers=auth_context["headers"])
    response=client.post("/api/v1/knowledge/draft",headers=auth_context["headers"],json={"query":"Does the product support PDF export?","strategy":"semantic"})
    assert response.status_code==200
    body=response.json()
    assert body["evidence_status"]=="insufficient" and body["citations"]==[]
    assert body["escalation_required"] is True and body["send_allowed"] is False
    assert "not retrieved" in body["escalation_reason"]


def test_empty_retrieval_abstains_without_calling_provider(auth_context, monkeypatch):
    monkeypatch.setattr(answer_generation,"get_generation_provider",lambda:MustNotRunProvider())
    response=auth_context["client"].post("/api/v1/knowledge/draft",headers=auth_context["headers"],json={"query":"How do I export chat transcripts?","strategy":"lexical"})
    assert response.status_code==200
    body=response.json()
    assert body["evidence_status"]=="insufficient" and body["citations"]==[]
    assert body["escalation_required"] is True and body["retrieved_chunk_count"]==0
    assert body["send_allowed"] is False


def test_unauthenticated_draft_is_rejected(client):
    response=client.post("/api/v1/knowledge/draft",json={"query":"How long do refunds take?"})
    assert response.status_code==401
