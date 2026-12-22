"""Compare semantic, BM25 lexical and RRF retrieval on labelled synthetic cases.

Run from the repository root after installing backend requirements:
    python scripts/evaluate_retrieval.py

This is a controlled regression benchmark, not production evidence.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.retrieval import (  # noqa: E402
    _as_vector, _rank_lexical, _rank_semantic, _rrf_fuse, get_embedding_model,
)


def metrics(ranked_ids, relevant_ids, k):
    """Return precision, recall, reciprocal rank and hit rate at k.

    Empty relevance sets are explicitly treated as unanswerable cases: recall
    and reciprocal rank are zero, and hit_rate is zero only when no candidate
    is returned (candidate presence is not proof of answerability).
    """
    relevant = set(relevant_ids)
    top = ranked_ids[:k]
    hits = [index + 1 for index, item_id in enumerate(top) if item_id in relevant]
    precision = len(set(top) & relevant) / k
    recall = len(set(top) & relevant) / len(relevant) if relevant else 0.0
    reciprocal_rank = 1 / hits[0] if hits else 0.0
    return {
        "precision_at_k": precision,
        "recall_at_k": recall,
        "mrr_at_k": reciprocal_rank,
        "hit_rate_at_k": 1.0 if hits else 0.0,
    }


def main():
    cases = json.loads((ROOT / "data" / "retrieval_eval.json").read_text(encoding="utf-8"))
    model = get_embedding_model()
    strategies = {"semantic": [], "lexical": [], "hybrid": []}
    per_query = []
    k = 3

    for index, case in enumerate(cases, start=1):
        corpus = [
            {"chunk_id": item["id"], "text": item["text"]}
            for item in case["corpus"]
        ]
        lexical = _rank_lexical(case["query"], corpus)
        vectors = [_as_vector(value) for value in model.embed([item["text"] for item in corpus])]
        embedded = [{**item, "vector": vector} for item, vector in zip(corpus, vectors)]
        query_vector = _as_vector(next(iter(model.query_embed(case["query"]))))
        semantic = _rank_semantic(query_vector, embedded)
        hybrid = _rrf_fuse([lexical, semantic])

        case_result = {
            "query_id": index,
            "query": case["query"],
            "answerable": bool(case["relevant_ids"]),
            "relevant_ids": case["relevant_ids"],
            "strategies": {},
        }
        for name, ranking in (("semantic", semantic), ("lexical", lexical), ("hybrid", hybrid)):
            ids = [item["chunk_id"] for item in ranking]
            measured = metrics(ids, case["relevant_ids"], k)
            strategies[name].append(measured)
            case_result["strategies"][name] = {
                **{key: round(value, 4) for key, value in measured.items()},
                "top_k_ids": ids[:k],
            }
        per_query.append(case_result)

    answerable = sum(bool(case["relevant_ids"]) for case in cases)
    report = {
        "dataset": "data/retrieval_eval.json",
        "queries": len(cases),
        "answerable_queries": answerable,
        "unanswerable_queries": len(cases) - answerable,
        "candidate_documents_per_query": "varies; see fixture",
        "k": k,
        "metrics": {},
        "per_query": per_query,
        "limitations": [
            "Synthetic, hand-authored relevance labels; not independently adjudicated.",
            "Small fixed candidate sets; results do not establish production retrieval quality.",
            "Unanswerable cases measure accidental relevant hits only; no abstention classifier is evaluated.",
            "Run downloads/loads the configured local embedding model; CI uses fake embeddings instead.",
        ],
    }
    for name, values in strategies.items():
        report["metrics"][name] = {
            metric: round(sum(row[metric] for row in values) / len(values), 4)
            for metric in ("precision_at_k", "recall_at_k", "mrr_at_k", "hit_rate_at_k")
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
