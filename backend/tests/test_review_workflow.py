from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.identity import UserAccount
from app.models.review import AnswerDraftRecord, ReviewAuditEvent
from app.services import answer_generation, retrieval


class ReviewFakeEmbeddingModel:
    def embed(self, texts):
        for _ in texts:
            yield [1.0, 0.0]

    def query_embed(self, query):
        yield [1.0, 0.0]


class ReviewSupportedProvider:
    provider_name = "review-test-provider"
    model_name = "review-test-model"

    def generate(self, query, evidence):
        return {
            "answer": "Refunds are processed within five business days.",
            "evidence_status": "supported",
            "citations": [evidence[0]["chunk_id"]],
            "escalation_reason": None,
        }


class ReviewInsufficientProvider:
    provider_name = "review-test-provider"
    model_name = "review-test-model"

    def generate(self, query, evidence):
        return {
            "answer": "I cannot verify this.",
            "evidence_status": "insufficient",
            "citations": [],
            "escalation_reason": "No supporting policy was found.",
        }


def setup_supported_draft(auth_context, monkeypatch):
    client = auth_context["client"]
    monkeypatch.setattr(retrieval, "get_embedding_model", lambda: ReviewFakeEmbeddingModel())
    monkeypatch.setattr(retrieval, "configured_model_name", lambda: "review-test-embedding")
    monkeypatch.setattr(answer_generation, "get_generation_provider", lambda: ReviewSupportedProvider())
    upload = client.post(
        "/api/v1/knowledge/sources",
        headers=auth_context["headers"],
        files={"file": ("refund-policy.txt", b"Refunds are processed within five business days.", "text/plain")},
    )
    assert upload.status_code == 201, upload.text
    indexed = client.post("/api/v1/knowledge/index", headers=auth_context["headers"])
    assert indexed.status_code == 200, indexed.text
    draft = client.post(
        "/api/v1/knowledge/draft",
        headers=auth_context["headers"],
        json={"query": "How long do refunds take?", "strategy": "semantic"},
    )
    assert draft.status_code == 200, draft.text
    return draft.json()


def approve_draft(client, headers, draft_id, answer=None):
    if answer is not None:
        edited = client.patch(
            f"/api/v1/reviews/drafts/{draft_id}",
            headers=headers,
            json={"answer": answer},
        )
        assert edited.status_code == 200, edited.text
    response = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/approve",
        headers=headers,
        json={"reason": "Verified against the current refund policy."},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_draft_persists_evidence_and_review_audit_events(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    assert draft["draft_id"]
    assert draft["review_status"] == "pending_review"
    assert draft["send_allowed"] is False
    assert draft["evidence_snapshot"]
    draft_id = draft["draft_id"]

    detail = client.get(f"/api/v1/reviews/drafts/{draft_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["original_answer"] == draft["answer"]
    assert detail.json()["evidence_snapshot"][0]["text"]

    events = client.get(f"/api/v1/reviews/drafts/{draft_id}/events", headers=headers)
    assert events.status_code == 200
    assert [item["event_type"] for item in events.json()["items"]] == ["created"]
    assert events.json()["items"][0]["event_hash"]
    integrity = client.get(f"/api/v1/reviews/drafts/{draft_id}/events/verify", headers=headers)
    assert integrity.status_code == 200
    assert integrity.json()["valid"] is True
    assert integrity.json()["event_count"] == 1


def test_reviewer_can_edit_then_approve_exact_final_text(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    draft_id = draft["draft_id"]
    final_text = "Your refund is processed within five business days."
    edited = client.patch(
        f"/api/v1/reviews/drafts/{draft_id}",
        headers=headers,
        json={"answer": final_text},
    )
    assert edited.status_code == 200, edited.text
    approved = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/approve",
        headers=headers,
        json={"reason": "Verified against the current refund policy."},
    )
    assert approved.status_code == 200, approved.text
    body = approved.json()
    assert body["review_status"] == "approved"
    assert body["approved_content_sha256"]
    assert body["send_allowed"] is False

    detail = client.get(f"/api/v1/reviews/drafts/{draft_id}", headers=headers).json()
    assert detail["answer"] == final_text
    assert detail["approved_content_sha256"] == body["approved_content_sha256"]

    events = client.get(f"/api/v1/reviews/drafts/{draft_id}/events", headers=headers).json()["items"]
    assert [item["event_type"] for item in events] == ["created", "edited", "approved"]
    assert events[-1]["content_snapshot"] == final_text
    assert events[-1]["new_content_sha256"] == body["approved_content_sha256"]
    integrity = client.get(f"/api/v1/reviews/drafts/{draft_id}/events/verify", headers=headers)
    assert integrity.status_code == 200 and integrity.json()["valid"] is True

    locked = client.patch(
        f"/api/v1/reviews/drafts/{draft_id}",
        headers=headers,
        json={"answer": "Changed after approval."},
    )
    assert locked.status_code == 409


def test_reject_draft_and_prevent_second_decision(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    draft_id = draft["draft_id"]
    rejected = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/reject",
        headers=headers,
        json={"reason": "Needs policy owner confirmation."},
    )
    assert rejected.status_code == 200
    assert rejected.json()["review_status"] == "rejected"
    second_decision = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/approve",
        headers=headers,
        json={},
    )
    assert second_decision.status_code == 409


def test_insufficient_evidence_draft_cannot_be_approved(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    monkeypatch.setattr(answer_generation, "get_generation_provider", lambda: ReviewInsufficientProvider())
    response = client.post(
        "/api/v1/knowledge/draft",
        headers=headers,
        json={"query": "Can I export chat transcripts to PDF?", "strategy": "lexical"},
    )
    assert response.status_code == 200
    draft_id = response.json()["draft_id"]
    approved = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/approve",
        headers=headers,
        json={},
    )
    assert approved.status_code == 409


def test_review_drafts_are_tenant_scoped_and_require_reviewer(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    draft_id = draft["draft_id"]

    other_tenant = "other-" + auth_context["tenant_id"]
    bootstrap = client.post(
        "/api/v1/auth/bootstrap",
        json={
            "bootstrap_token": "test-bootstrap-secret-value",
            "tenant_id": other_tenant,
            "email": "other-reviewer-" + auth_context["tenant_id"] + "@example.com",
            "password": "other-tenant-password-long",
            "role": "admin",
        },
    )
    assert bootstrap.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": bootstrap.json()["email"],
            "password": "other-tenant-password-long",
        },
    )
    other_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    hidden = client.get(f"/api/v1/reviews/drafts/{draft_id}", headers=other_headers)
    assert hidden.status_code == 404

    invitation = client.post(
        "/api/v1/users/invitations",
        headers=headers,
        json={"email": "agent-review-" + auth_context["tenant_id"] + "@example.com", "role": "agent"},
    )
    accepted = client.post(
        "/api/v1/users/invitations/accept",
        json={
            "invitation_token": invitation.json()["invitation_token"],
            "password": "agent-review-password-long",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": accepted.json()["email"],
            "password": "agent-review-password-long",
        },
    )
    agent_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    forbidden = client.get("/api/v1/reviews/drafts", headers=agent_headers)
    assert forbidden.status_code == 403


def test_send_authorization_allows_only_exact_approved_content(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    draft_id = draft["draft_id"]
    final_text = "Your refund is processed within five business days."
    approve_draft(client, headers, draft_id, final_text)

    allowed = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/send-authorization",
        headers=headers,
        json={"content": final_text},
    )
    assert allowed.status_code == 200, allowed.text
    body = allowed.json()
    assert body["authorized_for_send"] is True
    assert body["message_delivery_enabled"] is False
    assert body["message_sent"] is False
    assert body["authorized_content"] == final_text

    changed = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/send-authorization",
        headers=headers,
        json={"content": final_text + " Extra sentence."},
    )
    assert changed.status_code == 409


def test_send_authorization_denies_pending_rejected_and_insufficient_drafts(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    pending = setup_supported_draft(auth_context, monkeypatch)
    pending_check = client.post(
        f"/api/v1/reviews/drafts/{pending['draft_id']}/send-authorization",
        headers=headers,
        json={"content": pending["answer"]},
    )
    assert pending_check.status_code == 409

    rejected = setup_supported_draft(auth_context, monkeypatch)
    client.post(
        f"/api/v1/reviews/drafts/{rejected['draft_id']}/reject",
        headers=headers,
        json={"reason": "Not approved."},
    )
    rejected_check = client.post(
        f"/api/v1/reviews/drafts/{rejected['draft_id']}/send-authorization",
        headers=headers,
        json={"content": rejected["answer"]},
    )
    assert rejected_check.status_code == 409

    monkeypatch.setattr(answer_generation, "get_generation_provider", lambda: ReviewInsufficientProvider())
    insufficient = client.post(
        "/api/v1/knowledge/draft",
        headers=headers,
        json={"query": "Unverified question?", "strategy": "lexical"},
    ).json()
    insufficient_check = client.post(
        f"/api/v1/reviews/drafts/{insufficient['draft_id']}/send-authorization",
        headers=headers,
        json={"content": insufficient["answer"]},
    )
    assert insufficient_check.status_code == 409


def test_send_authorization_denies_other_tenant_and_tampered_approval(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    draft_id = draft["draft_id"]
    approve_draft(client, headers, draft_id)

    other_tenant = "gate-other-" + auth_context["tenant_id"]
    bootstrap = client.post(
        "/api/v1/auth/bootstrap",
        json={
            "bootstrap_token": "test-bootstrap-secret-value",
            "tenant_id": other_tenant,
            "email": "gate-other-" + auth_context["tenant_id"] + "@example.com",
            "password": "other-tenant-password-long",
            "role": "admin",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": bootstrap.json()["email"], "password": "other-tenant-password-long"},
    )
    other_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    hidden = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/send-authorization",
        headers=other_headers,
        json={"content": draft["answer"]},
    )
    assert hidden.status_code == 404

    with SessionLocal() as db:
        record = db.scalar(select(AnswerDraftRecord).where(AnswerDraftRecord.id == draft_id))
        record.current_answer = "Tampered after approval."
        db.commit()

    tampered = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/send-authorization",
        headers=headers,
        json={"content": "Tampered after approval."},
    )
    assert tampered.status_code == 409


def test_send_authorization_requires_approving_reviewer_to_remain_active(auth_context, monkeypatch):
    client = auth_context["client"]
    admin_headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    draft_id = draft["draft_id"]
    approve_draft(client, admin_headers, draft_id)

    invitation = client.post(
        "/api/v1/users/invitations",
        headers=admin_headers,
        json={"email": "backup-reviewer-" + auth_context["tenant_id"] + "@example.com", "role": "reviewer"},
    )
    assert invitation.status_code == 201, invitation.text
    accepted = client.post(
        "/api/v1/users/invitations/accept",
        json={
            "invitation_token": invitation.json()["invitation_token"],
            "password": "backup-reviewer-password-long",
        },
    )
    assert accepted.status_code == 201, accepted.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": accepted.json()["email"], "password": "backup-reviewer-password-long"},
    )
    reviewer_headers = {"Authorization": "Bearer " + login.json()["access_token"]}

    with SessionLocal() as db:
        record = db.scalar(select(AnswerDraftRecord).where(AnswerDraftRecord.id == draft_id))
        approving_user = db.get(UserAccount, record.reviewed_by_user_id)
        approving_user.is_active = False
        db.commit()

    denied = client.post(
        f"/api/v1/reviews/drafts/{draft_id}/send-authorization",
        headers=reviewer_headers,
        json={"content": draft["answer"]},
    )
    assert denied.status_code == 409


def test_review_audit_chain_detects_event_content_tampering(auth_context, monkeypatch):
    client = auth_context["client"]
    headers = auth_context["headers"]
    draft = setup_supported_draft(auth_context, monkeypatch)
    draft_id = draft["draft_id"]

    with SessionLocal() as db:
        event = db.scalar(
            select(ReviewAuditEvent)
            .where(ReviewAuditEvent.draft_id == draft_id)
            .order_by(ReviewAuditEvent.created_at.asc())
        )
        assert event is not None and event.event_hash
        event.content_snapshot = "tampered audit content"
        db.commit()

    integrity = client.get(
        f"/api/v1/reviews/drafts/{draft_id}/events/verify",
        headers=headers,
    )
    assert integrity.status_code == 200
    assert integrity.json()["valid"] is False
    assert integrity.json()["reason"] == "event_hash_mismatch"
