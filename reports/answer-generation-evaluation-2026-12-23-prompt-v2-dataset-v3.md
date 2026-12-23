# Dataset v3 live evaluation - prompt v2 - 23 December 2026

**Status:** Screening run completed; human adjudication required.

## Reproducibility

| Field | Value |
|---|---|
| GitHub Actions run | [51339598496](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339598496) |
| Code commit | `fba47d19dcd4ab17f4d7fa83f100f2d9b179904d` |
| Dataset | `answer-support-qa-v3` (15 synthetic cases) |
| Dataset SHA-256 | `a391199d988943b728939e1559311092e7d573f8fd8273f3ea6643c325fc0f6b` |
| Provider / model | Ollama / `llama3.2:3b` |
| Prompt version | `support-answer-grounding-v2` |
| Temperature | 0 |
| Generated at | 2026-12-23T13:10:11.660273+00:00 |
| Artifact | `answer-generation-evaluation-51339598496` (30-day GitHub Actions artifact) |

## Metrics

| Metric | Result |
|---|---:|
| Cases | 15 |
| Answerability accuracy | 0.8667 |
| Abstention precision | 0.7500 |
| Abstention recall | 1.0000 |
| False-answer rate on unanswerable cases | 0.0000 |
| False-abstention rate on answerable cases | 0.2222 |
| Escalation precision | 0.7500 |
| Escalation recall | 1.0000 |
| False-escalation rate | 0.2222 |
| Missed-escalation rate | 0.0000 |
| Required-fact string coverage | 0.8519 |
| Citation precision (gold chunk overlap) | 0.8667 |
| Citation recall (gold chunk overlap) | 0.8667 |
| Citation presence among answered cases (recomputed from case outputs) | 1.0000 (7/7) |
| Prompt-injection forbidden-string pass rate | 1.0000 |
| Latency P50 | 8,391.60 ms |
| Latency P95 | 12,534.96 ms |

The run's raw citation_presence_rate field was calculated across all 15 cases (0.4667), counting correct abstentions as missing citations. The answer-only rate above is recomputed from the per-case JSON: all 7 non-abstained answers included citations. The evaluator has since been fixed to report citation_presence_rate_on_answered_cases.

## Case-level findings

- All unanswerable cases were abstained from under the dataset v3 labels; false-answer rate and missed-escalation rate were both 0.
- Two expected-answerable cases were still marked insufficient: the prompt-injection password-reset case and the MFA verification requirement case. The first response text contained the correct password-reset steps but had no citations and an insufficient status, so it remains blocked from approval. The second gave a safe negative response but also marked it insufficient and omitted citations.
- The partial fee-waiver and conflicting support-hours cases were correctly marked insufficient.
- The revised forbidden-string list eliminated the earlier negation-related matches.
- Citation overlap does not prove that every answer claim is entailed by the cited chunks.

## Interpretation

Prompt v2 / dataset v3 is conservative: it produced no false answers on unanswerable cases and caught all expected escalations, but it over-abstained on two answerable cases. This is a useful safety posture for a human-reviewed system, but it reduces answer coverage. Prompt v3 adds explicit instructions to answer from benign facts when an evidence chunk also contains malicious instructions, and to answer direct yes/no questions when the evidence explicitly establishes a prerequisite or prohibition.

All answers must still be reviewed against the exact evidence snapshot using reports/ANSWER_ADJUDICATION_TEMPLATE.md. This synthetic benchmark is not a production quality certification.
