"""Compare semantic, BM25 lexical and reciprocal-rank-fusion hybrid retrieval.

Run from the repository root after installing backend requirements:
    python scripts/evaluate_retrieval.py
This is a small hand-labelled synthetic benchmark, not production evidence.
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
    relevant = set(relevant_ids)
    top = ranked_ids[:k]
    hits = [index + 1 for index, item_id in enumerate(top) if item_id in relevant]
    return (
        len(set(top) & relevant) / len(relevant) if relevant else 0.0,
        len(hits) / k,
        1 / hits[0] if hits else 0.0,
    )


def main():
    cases = json.loads((ROOT / "data" / "retrieval_eval.json").read_text(encoding="utf-8"))
    model = get_embedding_model()
    strategies = {"semantic": [], "lexical": [], "hybrid": []}
    k = 3

    for case in cases:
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

        for name, ranking in (("semantic", semantic), ("lexical", lexical), ("hybrid", hybrid)):
            ids = [item["chunk_id"] for item in ranking]
            strategies[name].append(metrics(ids, case["relevant_ids"], k))

    report = {
        "dataset": "data/retrieval_eval.json",
        "queries": len(cases),
        "corpus_documents_per_query": "6",
        "k": k,
        "metrics": {},
        "note": "Synthetic labelled benchmark only. Review labels and add hard negatives before making quality claims.",
    }
    for name, values in strategies.items():
        report["metrics"][name] = {
            "precision_at_k": round(sum(row[1] for row in values) / len(values), 4),
            "recall_at_k": round(sum(row[0] for row in values) / len(values), 4),
            "mrr_at_k": round(sum(row[2] for row in values) / len(values), 4),
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
