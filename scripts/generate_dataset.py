"""Generate a deterministic synthetic SaaS support ticket benchmark."""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SEED = 42
COUNTS = {
    "account_authentication": 150,
    "billing_payments": 150,
    "subscription_plans": 150,
    "technical_issues": 150,
    "integrations_api": 150,
    "data_reporting": 100,
    "feature_requests": 50,
    "security_privacy": 100,
}
SCENARIOS = {
    "account_authentication": ("Login issue", "I cannot sign in after resetting my password.", "Check account status and supported recovery steps."),
    "billing_payments": ("Unexpected charge", "I see a charge that I do not recognize on my latest invoice.", "Verify invoice details and billing policy; escalate disputed charges."),
    "subscription_plans": ("Change subscription", "I want to understand how to change my current subscription.", "Explain the documented plan-change process."),
    "technical_issues": ("Workspace error", "The workspace shows an error when I try to open a project.", "Collect diagnostics and follow the troubleshooting guide."),
    "integrations_api": ("API integration issue", "Our API integration is returning an authentication error.", "Check API credentials, scopes and documented integration steps."),
    "data_reporting": ("Report mismatch", "The dashboard totals do not match the exported report.", "Check date ranges, filters and reporting definitions."),
    "feature_requests": ("Feature suggestion", "It would help if the product supported custom approval stages.", "Record the request and explain the feature feedback process."),
    "security_privacy": ("Privacy request", "Please provide details about access to and deletion of our account data.", "Escalate to the authorized privacy or security team."),
}


def main():
    rng = random.Random(SEED)
    rows = []
    for category, count in COUNTS.items():
        subject, description, resolution = SCENARIOS[category]
        for index in range(count):
            rows.append({
                "ticket_id": f"SYN-{category[:3].upper()}-{index + 1:04d}",
                "subject": f"{subject} #{index + 1}",
                "description": description,
                "category": category,
                "priority": "high" if category == "security_privacy" else rng.choice(["low", "medium", "high"]),
                "expected_resolution": resolution,
                "requires_human_review": category == "security_privacy",
                "is_synthetic": True,
            })
    rng.shuffle(rows)
    splits = {"train": rows[:700], "validation": rows[700:850], "test": rows[850:]}
    (DATA / "raw").mkdir(parents=True, exist_ok=True)
    (DATA / "evaluation").mkdir(parents=True, exist_ok=True)

    def write(path, records):
        with path.open("w", encoding="utf-8") as handle:
            for row in records:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    write(DATA / "raw" / "tickets_1000.jsonl", rows)
    for name, records in splits.items():
        write(DATA / "evaluation" / f"{name}.jsonl", records)
    print(f"Generated {len(rows)} synthetic tickets (seed={SEED}).")


if __name__ == "__main__":
    main()
