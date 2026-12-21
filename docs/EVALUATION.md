# Evaluation Plan

## Dataset
1,000 deterministic synthetic tickets, generated with seed 42.
- Train/development: 700
- Validation: 150
- Test: 150

The current split is deterministic but not stratified. Category counts: account_authentication 150; billing_payments 150; subscription_plans 150; technical_issues 150; integrations_api 150; data_reporting 100; feature_requests 50; security_privacy 100.

## Planned metrics
- Classification: macro precision, macro recall, macro F1 and per-class confusion matrix.
- Retrieval: Recall@K, MRR and nDCG where judged relevant-document labels exist.
- Generation: answer correctness, faithfulness, citation support and abstention quality.
- Escalation: precision, recall and F1 for human-review requirement.
- Operations: P50/P95 latency, throughput, memory use and cost per ticket.

## Rules
- Record baseline before tuning.
- Do not tune prompts or retrieval on the held-out test set.
- Report dataset version, code commit, model version and configuration with each run.
- Do not invent or round metrics to make results look better.
- Synthetic benchmark scores do not establish real-world production performance.
