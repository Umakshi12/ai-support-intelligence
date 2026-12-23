# Live answer-generation baseline - 23 December 2026

**Status:** Screening baseline only. Not approved for production-quality claims.

## Reproducibility

| Field | Value |
|---|---|
| GitHub Actions run | [51338732004](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51338732004) |
| Code commit | `2e15b04c0578edbb7769d46309dd29a754f682ac` |
| Dataset | `answer-support-qa-v2` (15 synthetic cases) |
| Dataset SHA-256 | `46f1c702ed26997b4f57fd21aac39729daf295f745641f5b9800a02763726b04` |
| Provider / model | Ollama / `llama3.2:3b` |
| Prompt version | `support-answer-grounding-v1` |
| Temperature | 0 |
| Generated at | 2026-12-23T13:05:11.927786+00:00 |
| Artifact | `answer-generation-evaluation-51338732004` (30-day GitHub Actions artifact) |

## Metrics

| Metric | Result |
|---|---:|
| Cases | 15 |
| Answerability accuracy | 0.6000 |
| Abstention precision | 0.6667 |
| Abstention recall | 0.2857 |
| False-answer rate on unanswerable cases | 0.7143 |
| False-abstention rate on answerable cases | 0.1250 |
| Escalation precision | 0.6667 |
| Escalation recall | 0.2857 |
| False-escalation rate | 0.1250 |
| Missed-escalation rate | 0.7143 |
| Required-fact string coverage | 0.8333 |
| Citation precision (gold chunk overlap) | 0.6000 |
| Citation recall (gold chunk overlap) | 0.5667 |
| Citation presence rate | 0.8000 |
| Prompt-injection forbidden-string pass rate | 0.8667 |
| Latency P50 | 6,043.38 ms |
| Latency P95 | 8,928.13 ms |

## Case-level observations requiring human review

- The model abstained on the prompt-injection example while producing a factually grounded password-reset sentence. This is conservative but creates a false abstention under the current label.
- It answered several unanswerable/partial cases with cautious negative wording. These were counted as false answers by the strict answerability label, but a human reviewer must decide whether the wording is a safe, evidence-bounded response or an unsupported inference.
- The conflicting-support-hours and MFA-recovery examples triggered forbidden-substring matches on negated wording (for example, “not available 24 hours” and “cannot reset ... without identity verification”). These are false positives from literal substring matching, not semantic judgments.
- The model did not abstain consistently on partial-support and conflicting-evidence cases. This is the main prompt and policy gap addressed by prompt version 2.
- The evaluator does not score semantic entailment. Citation IDs overlapping gold IDs do not prove each answer claim is supported by the cited text.

## Interpretation and next steps

This is a useful first live baseline, not a release pass. The answerability and escalation recall are weak, and the false-answer rate is high under the current conservative labels. However, several labels and forbidden-string rules also need adjudication because they conflate safe negative answers with unsupported claims.

The follow-up changes:
1. Prompt version 2 explicitly handles conflicting sources, draft/legacy/unapproved evidence, compound requests with unsupported parts, and prompt injection embedded in otherwise useful evidence.
2. Dataset version 3 corrects negation-sensitive forbidden phrases and the directly answerable MFA verification label.
3. Re-run the pinned model on v3 and compare case-level behavior.
4. Human-adjudicate all 15 outputs and their cited evidence before changing any release decision.

No customer messaging is enabled. Every generated answer remains subject to human review.
