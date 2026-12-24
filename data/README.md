# Synthetic support-ticket data

All records produced by this repository are fictional synthetic examples. Never add real customer content, email addresses, phone numbers, credentials or production exports.

Run `python scripts/generate_dataset.py` from the repository root to generate:
- `raw/tickets_1000.jsonl` - the complete 1,000-record corpus.
- `evaluation/train.jsonl` - 700 records.
- `evaluation/validation.jsonl` - 150 records.
- `evaluation/test.jsonl` - 150 records.

The corpus covers eight SaaS support areas: account authentication, billing/payments, subscriptions, technical issues, integrations/API, data/reporting, feature requests and security/privacy. Records include synthetic case references, intent, product area, priority, tier, channel, expected handling guidance, required review facts and answerability/routing labels.

The generator uses seed 42, category-stratified splits and unique ticket IDs. `python scripts/validate_ticket_dataset.py` checks record counts, category distribution, split disjointness and coverage, required fields, synthetic flags and obvious email/phone patterns.

GitHub Actions workflow: [Synthetic ticket corpus validation](../.github/workflows/ticket-dataset.yml). It uploads a 30-day artifact containing the generated corpus and splits.

Important limitations: examples are templated synthetic data, not customer-representative language. Expected handling text and required-fact annotations are draft labels, not independently adjudicated gold answers. Do not use this dataset to claim production accuracy or customer outcomes.