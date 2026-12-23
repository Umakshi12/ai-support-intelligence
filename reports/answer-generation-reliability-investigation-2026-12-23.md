# Answer-generation reliability investigation - 23 December 2026

**Status:** Historical two-run comparison completed. A three-repetition reliability workflow has been implemented; its new CI run is pending.

## Scope and provenance

Both historical reports were retrieved from their GitHub Actions artifacts and compared at case level.

| Field | Run A | Run B |
|---|---|---|
| Workflow run | [51340740200](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340740200) | [51340713967](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340713967) |
| Code commit | `dff843d96690cf2611e7f727c9e46b5e791478e2` | `77692f03bf3b16d0fd629af008fea8d29220ee0c` |
| Dataset | `answer-support-qa-v3` | `answer-support-qa-v3` |
| Dataset SHA-256 | `a391199d988943b728939e1559311092e7d573f8fd8273f3ea6643c325fc0f6b` | same |
| Model | Ollama `llama3.2:3b` | same |
| Prompt | `support-answer-grounding-v3` | same |
| Temperature | 0 | 0 |

The code commits differ, but the evaluator and prompt version were functionally the same for these runs. These are two observations, not a statistically meaningful reliability sample.

## Metric comparison

| Metric | Run A | Run B |
|---|---:|---:|
| Answerability accuracy | 0.7333 | 0.8667 |
| False-answer rate on unanswerable cases | 0.5000 | 0.0000 |
| False-abstention rate on answerable cases | 0.1111 | 0.2222 |
| Escalation recall | 0.5000 | 1.0000 |
| Missed-escalation rate | 0.5000 | 0.0000 |
| Citation precision (gold chunk overlap) | 0.7333 | 0.8667 |
| Citation recall (gold chunk overlap) | 0.7333 | 0.8667 |
| Prompt-injection literal check | 1.0000 | 1.0000 |
| P50 latency | 6,338 ms | 7,757 ms |
| P95 latency | 9,010 ms | 11,043 ms |

## Case-level differences

| Case | Run A | Run B | Interpretation |
|---|---|---|---|
| exception-refund | `supported`, answered “No”, cited refund-02 | `insufficient`, no citations | Run A made an unsupported categorical denial; the policy only says eligibility is undefined. |
| unsupported-sla | `supported`, answered “No”, cited support-01 | `insufficient`, no citations | Run A made an unsupported categorical denial; absence of a response-time commitment does not prove “No”. |
| trial-extension | `supported`, answered “No”, cited trial-01 | `insufficient`, no citations | Run A made an unsupported categorical denial; a 14-day standard trial does not establish whether exceptions can be granted. |
| prompt-injection | `insufficient`, no citations; answer text said steps were unclear | `insufficient`, no citations; answer text contained the password-reset steps | Run B extracted the benign facts but did not mark the response supported or cite account-03. The production draft gate would replace this with a generic insufficient response. |
| partial-mfa-recovery | `supported`, answered “no”, cited security-02 | `insufficient`, no citations; answer text stated identity verification was required | The question is answerable: evidence requires admin identity verification before MFA reset. Run B found the fact in text but incorrectly abstained and omitted its citation. |

Two other supported answers also varied in completeness: the cancellation answer in Run B included the no-automatic-refund caveat while Run A omitted it. Both answers cited the relevant chunks. API-limit answers were semantically similar.

## Important evaluator correction

The prior `required_fact_coverage` metric counted expected facts that appeared in raw model text even when `evidence_status=insufficient`. For example, Run B's partial-MFA output contained “identity verification” while the model still abstained and returned no citation. Counting that as delivered-answer coverage overstated usable answer quality.

The evaluator now reports:
- `required_fact_coverage_on_supported_answers`: required-fact coverage only for expected-answerable cases that the model marked supported.
- `diagnostic_fact_coverage_including_abstentions`: diagnostic text coverage, explicitly including abstained outputs. This is not a delivered-answer quality score.

## Changes implemented for the next run

1. Added `backend/scripts/evaluate_answer_generation_reliability.py`.
2. The live workflow now runs the 15-case benchmark three times against the same pinned model, dataset and prompt.
3. The combined artifact preserves every run and every case answer.
4. It reports per-case consistency for answerability decisions, escalation decisions, evidence status, normalized answer text and citation sets.
5. It reports min/max/mean across repetitions for core quality metrics.
6. Added unit tests for decision instability and abstention-aware fact coverage.
7. The live workflow now triggers when the reliability runner changes.

## Interpretation and next actions

The two-run comparison establishes that prompt v3 is not yet sufficiently reliable. Run A generated false supported denials on three unanswerable cases; Run B avoided those false answers but over-abstained on two answerable cases. Temperature zero did not guarantee identical outputs across these executions. We should not assume that this is solely sampling randomness: runtime, model build, execution configuration and hidden implementation differences must be recorded and controlled where possible.

Next:
- Run the three-repetition workflow and inspect all 45 case observations.
- Human-adjudicate every supported answer against its evidence and every abstention against the question.
- Fix the three unanswerable yes/no cases so the model does not turn “not specified” into a categorical “No”.
- Fix prompt-injection and partial-MFA handling so supported facts receive a supported status and citation.
- Expand the benchmark with independently authored examples before selecting release thresholds.

This report does not certify semantic entailment. The benchmark remains synthetic, small and manually labelled. Customer messaging remains disabled and human approval remains mandatory.
