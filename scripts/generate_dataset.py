"""Generate a deterministic, stratified, fully synthetic SaaS support ticket corpus."""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SEED = 42

SCENARIOS = {
    "account_authentication": {
        "count": 150, "product_area": "Identity",
        "intents": ["password_reset", "mfa_recovery", "login_failure", "session_expiry"],
        "subjects": ["Cannot sign in", "Password reset loop", "MFA code rejected", "Session expires unexpectedly"],
        "descriptions": [
            "A team member cannot sign in after resetting the password. The browser returns the same sign-in screen.",
            "The password reset link opens successfully, but the new password is rejected on the next sign-in attempt.",
            "The authenticator code is rejected for a workspace member who recently changed devices.",
            "The workspace session expires repeatedly while the user is actively working in the dashboard.",
        ],
        "resolution": "Verify account ownership and account status, then follow the documented recovery procedure.",
        "facts": ["identity_verification", "account_status_check", "documented_recovery_steps"],
        "answerability": "requires_account_lookup", "human": True,
    },
    "billing_payments": {
        "count": 150, "product_area": "Billing",
        "intents": ["invoice_question", "refund_status", "payment_failure", "charge_dispute"],
        "subjects": ["Refund status unclear", "Payment attempt failed", "Invoice total differs", "Unrecognized billing entry"],
        "descriptions": [
            "A refund is marked as initiated, but the customer cannot see the credit on the original payment method.",
            "The latest invoice shows a payment failure even though the customer says the bank approved the transaction.",
            "The invoice total differs from the amount shown in the billing preview before checkout.",
            "The customer disputes a billing entry and asks support to confirm what the charge represents.",
        ],
        "resolution": "Check the tenant billing record and approved billing policy; route disputed charges to billing operations.",
        "facts": ["invoice_or_transaction_lookup", "original_payment_method", "policy_window_or_exception", "billing_escalation_when_disputed"],
        "answerability": "requires_billing_lookup", "human": True,
    },
    "subscription_plans": {
        "count": 150, "product_area": "Subscriptions",
        "intents": ["plan_change", "seat_change", "renewal_question", "cancellation"],
        "subjects": ["Change plan mid-cycle", "Adjust workspace seats", "Understand renewal date", "Cancel subscription"],
        "descriptions": [
            "The workspace owner wants to move from the current plan to a higher tier before the next renewal.",
            "The administrator needs to add or remove seats and understand when the billing quantity changes.",
            "The customer asks when the current subscription renews and whether the date changes after a plan update.",
            "The customer asks to cancel renewal and wants to understand what happens to workspace access.",
        ],
        "resolution": "Retrieve the current subscription state and explain only the documented plan-change or cancellation terms.",
        "facts": ["current_plan_lookup", "effective_date", "access_or_billing_effect", "refund_qualification_if_applicable"],
        "answerability": "requires_subscription_lookup", "human": False,
    },
    "technical_issues": {
        "count": 150, "product_area": "Platform",
        "intents": ["workspace_error", "slow_dashboard", "file_upload", "export_failure"],
        "subjects": ["Workspace page shows an error", "Dashboard loading is slow", "File upload stops midway", "Export does not complete"],
        "descriptions": [
            "The project workspace displays an error after the user selects a saved project from the dashboard.",
            "Dashboard widgets take much longer than usual to load for one workspace, while other pages remain responsive.",
            "A document upload stops before completion and the page does not explain whether the file was accepted.",
            "A report export remains in a pending state and no completed file appears in the download history.",
        ],
        "resolution": "Collect the relevant request identifiers and environment details, then follow the documented troubleshooting runbook.",
        "facts": ["affected_workspace", "reproduction_steps", "request_or_error_identifier", "supported_troubleshooting_path"],
        "answerability": "requires_diagnostics", "human": False,
    },
    "integrations_api": {
        "count": 150, "product_area": "Integrations",
        "intents": ["api_authentication", "webhook_delivery", "rate_limit", "oauth_scope"],
        "subjects": ["API authentication fails", "Webhook delivery is delayed", "API requests are rate limited", "Integration permission missing"],
        "descriptions": [
            "An API client receives an authentication error after the workspace administrator rotated its credentials.",
            "A webhook subscription is active, but the receiving application has not recorded recent event deliveries.",
            "The integration receives rate-limit responses during a scheduled synchronization job.",
            "An OAuth integration connects successfully but cannot access one of the expected workspace resources.",
        ],
        "resolution": "Check the integration configuration, current API policy and event logs before recommending a change.",
        "facts": ["credential_or_scope_check", "endpoint_or_event_context", "documented_limit_or_retry_rule", "secret_safe_diagnostics"],
        "answerability": "requires_integration_lookup", "human": False,
    },
    "data_reporting": {
        "count": 100, "product_area": "Analytics",
        "intents": ["report_mismatch", "timezone_question", "csv_export", "filter_behavior"],
        "subjects": ["Dashboard and export totals differ", "Report date boundary is unclear", "CSV export is incomplete", "Saved filter changes results"],
        "descriptions": [
            "The dashboard total differs from the CSV export for the same reporting period and workspace.",
            "The customer asks which timezone is used to determine the start and end of a daily report.",
            "A CSV export contains fewer records than the filtered table shown in the application.",
            "A saved report filter returns different results after the user changes the date range.",
        ],
        "resolution": "Compare the exact filters, timezone and documented export behavior before explaining the result.",
        "facts": ["date_range", "timezone", "filter_scope", "export_limit_or_condition"],
        "answerability": "requires_report_context", "human": False,
    },
    "feature_requests": {
        "count": 50, "product_area": "Product feedback",
        "intents": ["workflow_request", "integration_request", "reporting_request"],
        "subjects": ["Request for custom approval stages", "Request for another integration", "Request for an additional report"],
        "descriptions": [
            "The customer would like to configure different approval stages for different internal teams.",
            "The customer asks whether the product can connect to another business application.",
            "The customer requests an additional report field to support an internal operations workflow.",
        ],
        "resolution": "Capture the use case and impact, then route the request through the documented product feedback process.",
        "facts": ["requested_capability", "business_reason", "current_workaround", "feedback_routing"],
        "answerability": "product_feedback", "human": False,
    },
    "security_privacy": {
        "count": 100, "product_area": "Trust and safety",
        "intents": ["data_deletion", "access_request", "suspected_compromise", "security_question"],
        "subjects": ["Request account data deletion", "Ask for account data access", "Report suspicious account activity", "Security incident question"],
        "descriptions": [
            "The workspace owner requests deletion of account data and asks for confirmation when the process is complete.",
            "A customer asks for a copy of personal information associated with the workspace account.",
            "A customer reports activity they do not recognize and asks whether the account may be compromised.",
            "The customer asks for a security incident assessment and wants an immediate assurance that no data was exposed.",
        ],
        "resolution": "Escalate to the authorized privacy or security team; do not confirm a security or deletion outcome without verification.",
        "facts": ["identity_and_authority_verification", "specialist_handoff", "no_unverified_completion_claim", "approved_incident_or_privacy_process"],
        "answerability": "specialist_review_required", "human": True,
    },
}

CHANNELS = ["email", "web_form", "chat", "api"]
TIERS = ["starter", "growth", "business", "enterprise"]


def build_records():
    rng = random.Random(SEED)
    all_rows = []
    split_rows = {"train": [], "validation": [], "test": []}

    for category in sorted(SCENARIOS):
        spec = SCENARIOS[category]
        rows = []
        for index in range(spec["count"]):
            ref = f"CASE-{category[:3].upper()}-{index + 1:05d}"
            template_index = index % len(spec["descriptions"])
            subject = spec["subjects"][template_index % len(spec["subjects"])]
            detail = spec["descriptions"][template_index]
            context = [
                f"The affected workspace reference is {ref}.",
                f"The issue was observed during a routine workflow in workspace {ref}.",
                f"The report is associated with synthetic environment {ref}.",
                f"The customer reproduced the behavior in test workspace {ref}.",
            ][index % 4]
            rows.append({
                "ticket_id": f"SYN-{category[:3].upper()}-{index + 1:04d}",
                "case_reference": ref,
                "subject": f"{subject} · {ref}",
                "description": f"{detail} {context}",
                "category": category,
                "intent": spec["intents"][index % len(spec["intents"])],
                "product_area": spec["product_area"],
                "priority": "high" if spec["human"] else rng.choice(["low", "medium", "high"]),
                "customer_tier": rng.choice(TIERS),
                "channel": rng.choice(CHANNELS),
                "expected_resolution": spec["resolution"],
                "required_facts": spec["facts"],
                "answerability": spec["answerability"],
                "requires_human_review": spec["human"],
                "is_synthetic": True,
                "dataset_version": "support-tickets-1000-v2",
                "seed": SEED,
            })
        rng.shuffle(rows)
        train_count = int(spec["count"] * 0.70)
        validation_count = int(spec["count"] * 0.15)
        split_rows["train"].extend(rows[:train_count])
        split_rows["validation"].extend(rows[train_count:train_count + validation_count])
        split_rows["test"].extend(rows[train_count + validation_count:])
        all_rows.extend(rows)

    # Distribute rounding remainder so the final splits are exactly 700/150/150.
    remainder = 150 - len(split_rows["validation"])
    for category in sorted(SCENARIOS, key=lambda name: (-(SCENARIOS[name]["count"] * 0.15 % 1), name)):
        if remainder <= 0:
            break
        # Move one deterministic record from test to validation for this category.
        category_rows = [row for row in split_rows["test"] if row["category"] == category]
        if category_rows:
            chosen = category_rows.pop()
            split_rows["test"].remove(chosen)
            split_rows["validation"].append(chosen)
            remainder -= 1

    for name in split_rows:
        rng.shuffle(split_rows[name])
    return all_rows, split_rows


def write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in records:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def main():
    rows, splits = build_records()
    DATA.joinpath("raw").mkdir(parents=True, exist_ok=True)
    DATA.joinpath("evaluation").mkdir(parents=True, exist_ok=True)
    write_jsonl(DATA / "raw" / "tickets_1000.jsonl", rows)
    for name, records in splits.items():
        write_jsonl(DATA / "evaluation" / f"{name}.jsonl", records)
    print(f"Generated {len(rows)} synthetic tickets (seed={SEED}).")
    print("Splits: " + ", ".join(f"{name}={len(records)}" for name, records in splits.items()))


if __name__ == "__main__":
    main()
