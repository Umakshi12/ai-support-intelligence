# Real-model retrieval benchmark report

**Run date:** 2026-12-22  
**GitHub Actions run:** [51015014022](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51015014022)  
**Workflow:** `.github/workflows/retrieval-benchmark.yml`  
**Artifact:** `retrieval-evaluation-cc33cc6a55ff3f453b859ce36a1268b5e00f4ef0` (artifact ID `17528682304`)  
**Dataset:** `data/retrieval_eval.json`  
**Embedding model:** configured FastEmbed default, `BAAI/bge-small-en-v1.5`  
**Queries:** 20 total: 19 answerable, 1 unanswerable  
**Cut-off:** K=3

## Aggregate results

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

## Interpretation

- Semantic retrieval produced the highest MRR@3 in this fixture, meaning the first relevant result appeared earliest on average.
- Semantic and hybrid retrieval tied on Recall@3 and HitRate@3. Hybrid did not improve these aggregate measures over semantic retrieval and had a lower MRR@3.
- BM25 lexical retrieval was weaker on all four reported aggregate metrics in this specific fixture. It may still help with exact terms and should remain available for further evaluation.
- These results do not justify changing the API's hybrid default by themselves. The benchmark is small and synthetic; expand and independently review relevance labels before making a default-strategy decision.

## Notable cases

- Semantic retrieval ranked the relevant MFA recovery document first for the authenticator-app recovery query; lexical retrieval did not return it in the top three, while hybrid ranked it second.
- For the duplicate-charge refund query, semantic ranked the relevant refund policy first; lexical missed it in the top three and hybrid ranked it second.
- For the add-a-team-member query, semantic ranked the relevant invitation document first, hybrid ranked it third, and lexical missed it in the top three.
- For the unanswerable PDF chat-transcript export query, all strategies still returned three documents. This is evidence that retrieval ranking alone does not implement abstention.

## Limitations

- The fixture contains only 20 hand-authored synthetic queries and synthetic candidate documents.
- Relevance judgments have not been independently adjudicated; these numbers are regression evidence for this fixture, not production-quality claims.
- The one unanswerable case only checks whether a relevant ID was returned. There is no calibrated no-answer classifier, confidence threshold, or abstention evaluation.
- Precision@3 is affected by the small candidate set and the number of relevant documents per query.
- This benchmark does not measure latency, throughput, cost, answer faithfulness, customer outcomes, or performance on a representative production corpus.
- Regular CI uses a deterministic fake embedder; this manually triggered workflow is the real-model run.

## Decision

Keep all three retrieval strategies available and retain the current API default until a larger, independently reviewed benchmark supports a change. Next, improve evaluation diagnostics and relevance-label quality, then implement grounded answer drafting with chunk-level citations and explicit abstention. Customer-facing sending must remain blocked until a server-verified human approval workflow exists.
