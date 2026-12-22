"""Evaluate retrieval against a small, explicitly synthetic labelled fixture.

Run from repository root after installing backend requirements:
    python scripts/evaluate_retrieval.py
The script uses the same local embedding model as the API. Metrics are a
synthetic smoke benchmark, not a claim about real support traffic.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.retrieval import _as_vector, _cosine_similarity, get_embedding_model  # noqa: E402


def main():
    dataset_path = ROOT / "data" / "retrieval_eval.json"
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    model = get_embedding_model()
    corpus = []
    for case in cases:
        for item in case["corpus"]:
            corpus.append(item)
    corpus_texts = [item["text"] for item in corpus]
    corpus_vectors = [_as_vector(vector) for vector in model.embed(corpus_texts)]

    recalls, reciprocal_ranks, precisions = [], [], []
    k = 3
    for case in cases:
        query_vector = _as_vector(next(iter(model.query_embed(case["query"]))))
        ranked = sorted(
            zip(corpus, corpus_vectors),
            key=lambda pair: _cosine_similarity(query_vector, pair[1]),
            reverse=True,
        )[:k]
        relevant = set(case["relevant_ids"])
        retrieved = [item["id"] for item, _ in ranked]
        hits = [index + 1 for index, item_id in enumerate(retrieved) if item_id in relevant]
        recalls.append(len(set(retrieved) & relevant) / len(relevant) if relevant else 0.0)
        precisions.append(len(hits) / k)
        reciprocal_ranks.append(1 / hits[0] if hits else 0.0)

    print(json.dumps({
        "dataset": str(dataset_path.relative_to(ROOT)),
        "queries": len(cases),
        "k": k,
        "precision_at_k": round(sum(precisions) / len(precisions), 4),
        "recall_at_k": round(sum(recalls) / len(recalls), 4),
        "mrr_at_k": round(sum(reciprocal_ranks) / len(reciprocal_ranks), 4),
        "note": "Synthetic fixture only; inspect labels and model behavior before drawing conclusions.",
    }, indent=2))


if __name__ == "__main__":
    main()
