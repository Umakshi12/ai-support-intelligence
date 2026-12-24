"""Validate the synthetic 1,000-ticket corpus and deterministic split hygiene."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

EXPECTED_COUNTS = {
    "account_authentication": 150,
    "billing_payments": 150,
    "subscription_plans": 150,
    "technical_issues": 150,
    "integrations_api": 150,
    "data_reporting": 100,
    "feature_requests": 50,
    "security_privacy": 100,
}
EXPECTED_SPLITS = {"train": 700, "validation": 150, "test": 150}
REQUIRED_FIELDS = {
    "ticket_id", "case_reference", "subject", "description", "category",
    "intent", "product_area", "priority", "customer_tier", "channel",
    "expected_resolution", "required_facts", "answerability",
    "requires_human_review", "is_synthetic", "dataset_version", "seed",
}
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d ().-]{8,}\d)(?!\w)")


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def validate(data_dir: Path) -> dict:
    raw_path = data_dir / "raw" / "tickets_1000.jsonl"
    raw = read_jsonl(raw_path)
    errors = []
    if len(raw) != 1000:
        errors.append(f"Expected 1000 raw tickets, found {len(raw)}")

    ids = [row.get("ticket_id") for row in raw]
    if len(set(ids)) != len(ids):
        errors.append("Duplicate ticket_id values found")

    counts = Counter(row.get("category") for row in raw)
    if dict(counts) != EXPECTED_COUNTS:
        errors.append(f"Category distribution mismatch: {dict(counts)}")

    raw_ids = set(ids)
    split_ids = {}
    for split, expected_count in EXPECTED_SPLITS.items():
        rows = read_jsonl(data_dir / "evaluation" / f"{split}.jsonl")
        current_ids = [row.get("ticket_id") for row in rows]
        split_ids[split] = set(current_ids)
        if len(rows) != expected_count:
            errors.append(f"{split}: expected {expected_count}, found {len(rows)}")
        if len(set(current_ids)) != len(current_ids):
            errors.append(f"{split}: duplicate ticket IDs")
        if not set(current_ids).issubset(raw_ids):
            errors.append(f"{split}: contains ticket IDs absent from raw corpus")
        for row in rows:
            missing = REQUIRED_FIELDS - set(row)
            if missing:
                errors.append(f"{split}: {row.get('ticket_id')} missing {sorted(missing)}")
            if row.get("is_synthetic") is not True:
                errors.append(f"{split}: non-synthetic record {row.get('ticket_id')}")
            text = row.get("subject", "") + " " + row.get("description", "")
            if EMAIL_RE.search(text) or PHONE_RE.search(text):
                errors.append(f"{split}: possible contact information in {row.get('ticket_id')}")

    if split_ids["train"] & split_ids["validation"] or split_ids["train"] & split_ids["test"] or split_ids["validation"] & split_ids["test"]:
        errors.append("Ticket ID leakage detected across splits")
    union_ids = set().union(*split_ids.values())
    if len(union_ids) != 1000 or union_ids != raw_ids:
        errors.append("Train/validation/test splits do not cover the raw corpus exactly")

    digest = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    result = {
        "status": "passed" if not errors else "failed",
        "raw_ticket_count": len(raw),
        "category_counts": dict(sorted(counts.items())),
        "split_counts": {name: len(split_ids[name]) for name in EXPECTED_SPLITS},
        "unique_ticket_ids": len(set(ids)),
        "raw_sha256": digest,
        "errors": errors,
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    args = parser.parse_args()
    result = validate(args.data_dir)
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
