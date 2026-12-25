"""Seed a deterministic pending review draft for the Playwright browser suite."""
import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.identity import UserAccount
from app.models.review import AnswerDraftRecord, ReviewAuditEvent
from app.services.audit_chain import append_review_audit_event

EMAIL = "e2e-admin@example.com"
QUERY = "How do I reset my account password?"
ANSWER = "Use the password reset link on the sign-in screen. Follow the email instructions to choose a new password."


def main() -> None:
    db = SessionLocal()
    try:
        user = db.scalar(select(UserAccount).where(UserAccount.email == EMAIL))
        if user is None:
            raise RuntimeError("E2E administrator was not bootstrapped.")

        now = datetime.now(timezone.utc)
        draft_id = str(uuid.uuid4())
        digest = hashlib.sha256(ANSWER.encode("utf-8")).hexdigest()
        db.add(AnswerDraftRecord(
            id=draft_id,
            tenant_id=user.tenant_id,
            created_by_user_id=user.id,
            query=QUERY,
            original_answer=ANSWER,
            current_answer=ANSWER,
            evidence_status="supported",
            citations=[{
                "chunk_id": "e2e-fixture-chunk",
                "source_id": "e2e-fixture-source",
                "source_name": "Account Help Guide",
                "chunk_index": 0,
                "char_start": 0,
                "char_end": 120,
            }],
            evidence_snapshot=[{
                "chunk_id": "e2e-fixture-chunk",
                "source_name": "Account Help Guide",
                "chunk_index": 0,
                "char_start": 0,
                "char_end": 120,
                "text": "To reset a password, select Forgot password on the sign-in page and follow the instructions sent to your registered email.",
            }],
            retrieval_strategy="hybrid",
            generation_provider="e2e-fixture",
            generation_model="deterministic-fixture",
            escalation_required=False,
            escalation_reason=None,
            review_status="pending_review",
            created_at=now,
            updated_at=now,
        ))
        append_review_audit_event(db, ReviewAuditEvent(
            id=str(uuid.uuid4()),
            tenant_id=user.tenant_id,
            draft_id=draft_id,
            actor_user_id=user.id,
            event_type="created",
            previous_status=None,
            new_status="pending_review",
            previous_content_sha256=None,
            new_content_sha256=digest,
            content_snapshot=ANSWER,
            event_metadata={"source": "playwright-fixture"},
            created_at=now,
        ))
        # A second draft intentionally has insufficient evidence. The UI must
        # prevent approval while still allowing a reviewer to reject it.
        insufficient_id = str(uuid.uuid4())
        insufficient_answer = "I don't have enough verified information to confirm refund eligibility. A support specialist should review this request."
        insufficient_digest = hashlib.sha256(insufficient_answer.encode("utf-8")).hexdigest()
        older = now - timedelta(seconds=1)
        db.add(AnswerDraftRecord(
            id=insufficient_id,
            tenant_id=user.tenant_id,
            created_by_user_id=user.id,
            query="Can you guarantee a refund for a used annual subscription?",
            original_answer=insufficient_answer,
            current_answer=insufficient_answer,
            evidence_status="insufficient",
            citations=[],
            evidence_snapshot=[{
                "chunk_id": "e2e-insufficient-chunk",
                "source_name": "Refund Policy",
                "chunk_index": 0,
                "char_start": 0,
                "char_end": 90,
                "text": "The processing timeline does not define eligibility for used annual subscriptions.",
            }],
            retrieval_strategy="hybrid",
            generation_provider="e2e-fixture",
            generation_model="deterministic-fixture",
            escalation_required=True,
            escalation_reason="The evidence does not define eligibility for this refund request.",
            review_status="pending_review",
            created_at=older,
            updated_at=older,
        ))
        append_review_audit_event(db, ReviewAuditEvent(
            id=str(uuid.uuid4()),
            tenant_id=user.tenant_id,
            draft_id=insufficient_id,
            actor_user_id=user.id,
            event_type="created",
            previous_status=None,
            new_status="pending_review",
            previous_content_sha256=None,
            new_content_sha256=insufficient_digest,
            content_snapshot=insufficient_answer,
            event_metadata={"source": "playwright-fixture", "evidence_status": "insufficient"},
            created_at=older,
        ))
        db.commit()
        print(f"Seeded browser test drafts: {draft_id}, {insufficient_id}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
