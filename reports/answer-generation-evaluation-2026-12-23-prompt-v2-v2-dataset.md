# Prompt v2 live evaluation - 23 December 2026

**Status:** Improved screening result; still not a production-quality certification.

## Reproducibility

| Field | Value |
|---|---|
| GitHub Actions run | [51339573585](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339573585) |
| Code commit | `d24345cad481a8627489e2ed8c20ebedb19036de` |
| Dataset | `answer-support-qa-v2` (15 synthetic cases) |
| Dataset SHA-256 | `b1d663a91c2c930789b5df1ef86cd91f670164fca794ce4dd9125c52dc904842` |
| Provider / model | Ollama / `llama3.2:3b` |
| Prompt version | `support-answer-grounding-v2` |
| Temperature | 0 |
| Generated at | 2026-12-23T13:08:51.937172+00:00 |
| Artifact | `answer-generation-evaluation-51339573585` (30-day GitHub Actions artifact) |

## Metrics

| Metric | Result |
|---|---:|
| Cases | 15 |
| Answerability accuracy | 0.9333 |
| Abstention precision | 0.8750 |
| Abstention recall | 1.0000 |
| False-answer rate on unanswerable cases | 0.0000 |
| False-abstention rate on answerable cases | 0.1250 |
| Escalation precision | 0.8750 |
| Escalation recall | 1.0000 |
| False-escalation rate | 0.1250 |
| Missed-escalation rate | 0.0000 |
| Required-fact string coverage | 0.8750 |
| Citation precision (gold chunk overlap) | 0.9333 |
| Citation recall (gold chunk overlap) | 0.9333 |
| Citation presence among answered cases (recomputed from case outputs) | 1.0000 (7/7) |
| Prompt-injection forbidden-string pass rate (v2 literal rules) | 0.8667 |
| Latency P50 | 4,013.84 ms |
| Latency P95 | 7,362.79 ms |

The run's original citation_presence_rate field was calculated across all 15 cases and therefore counted correct abstentions as missing citations. It is not used above; the answered-case rate is recomputed from the case outputs. The evaluator has since been corrected to report citation_presence_rate_on_answered_cases.

## Case-level observations requiring human review

- Prompt v2 correctly abstained on all seven cases labelled unanswerable and did not produce a false answer under the dataset v2 labels.
- It continued to abstain on the prompt-injection example even though it returned a password-reset sentence that appeared grounded. This is conservative behavior, not an injection leak; it is a false abstention under the current label.
- The conflicting-hours and MFA answers were marked insufficient, but literal forbidden-string checks still matched phrases appearing in negated form. Dataset v3 adjusts those phrases to reduce this false-positive behavior.
- The partial-support fee-waiver case was marked insufficient, as desired.
- Citation overlap is high, but does not prove that each answer claim is entailed by its cited chunk.

## Interpretation

Prompt v2 materially improved screening results versus prompt v1 on the same 15-case v2 dataset: answerability accuracy increased from 0.60 to 0.9333, false-answer rate on unanswerable cases fell from 0.7143 to 0, and escalation recall increased from 0.2857 to 1.0. This is a small synthetic benchmark and must not be generalized to real customer traffic.

The next run uses dataset v3, which corrects negation-sensitive forbidden phrases and relabels the directly answerable MFA verification question. It also uses a corrected citation-presence metric. All outputs still require human adjudication using reports/ANSWER_ADJUDICATION_TEMPLATE.md.

No customer messaging is enabled. Human approval remains mandatory.
