"""Seed a deterministic pending review draft for the Playwright browser suite."""
import hashlib
import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.identity import UserAccount
from app.models.review import AnswerDraftRecord, ReviewAuditEvent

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
        db.add(ReviewAuditEvent(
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
        db.commit()
        print(f"Seeded browser test draft: {draft_id}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
