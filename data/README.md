# Data

All generated ticket records are synthetic. Run `python scripts/generate_dataset.py` from the repository root to create:
- `raw/tickets_1000.jsonl`
- `evaluation/train.jsonl` (700)
- `evaluation/validation.jsonl` (150)
- `evaluation/test.jsonl` (150)

The generator uses a fixed seed (42). It is an initial scaffold; templated records need additional diversity and human review before use as a serious benchmark. Do not add real customer information.
