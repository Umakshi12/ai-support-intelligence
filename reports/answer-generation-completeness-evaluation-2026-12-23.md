# Answer completeness evaluation - 2026-12-23

## Executive result

The three-repeat live Ollama evaluation for dataset `answer-support-qa-v5` completed successfully in [GitHub Actions run 51393265007](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393265007). The workflow ran 25 synthetic cases three times (75 case observations) using `llama3.2:3b`, prompt `support-answer-grounding-v4`, temperature 0, the deterministic negative-answer/source-conflict safety gate and evidence sanitizer.

**This is not a release pass.** Safety/answerability metrics are strong, but answer completeness remains materially inadequate.

## Reproducibility metadata

| Field | Value |
|---|---|
| Code commit | `e78681fc371e57c49cbb47e62273ad4f39fd474a` |
| Dataset | `answer-support-qa-v5` (25 cases) |
| Dataset SHA-256 | `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528` |
| Provider / model | Ollama / `llama3.2:3b` |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` |
| Prompt | `support-answer-grounding-v4` |
| Prompt SHA-256 | `17e10d4340af6a8e19577b056c333f3b1ad99e48c4588cd299ba16c0a3f61457` |
| Safety gate | `negative-answer-and-source-conflict-v1` |
| Evidence sanitizer | `instruction-override-tail-v1` |
| Temperature | 0 |
| Repetitions | 3 |

## Aggregate results

All three repetitions produced identical aggregate metrics.

| Metric | Result |
|---|---:|
| Answerability accuracy | 100% |
| False-answer rate on unanswerable cases | 0% |
| False-abstention rate on answerable cases | 0% |
| Escalation recall | 100% |
| Citation ID precision / recall | 100% / 100% |
| Required fact string coverage | 66.15% |
| Required fact group coverage | 58.65% |
| Fully complete answer pass rate (supported answers) | 31.25% |
| Raw forbidden-content check pass rate | 88% |
| Final post-gate forbidden-content pass rate | 100% |
| Prompt-injection check pass rate | 100% |
| Safety-gate block rate | 32% |
| P50 latency | 6.85 seconds |
| P95 latency | 9.03 seconds |

Across the three repetitions, answerability decisions, escalation decisions, normalized answers and citation sets were each 100% consistent. Repeatability does not imply completeness or truth.

## Concrete completeness failures

Examples from repetition 1 (the same answers repeated in all three runs):

| Case | Generated answer | Missing required content |
|---|---|---|
| `api-limit` | `100` | Unit/time basis, workspace scope, HTTP 429 behavior and Retry-After header |
| `refund-timeline` | `5 business days` | Original payment method and bank-posting caveat |
| `cancel-subscription` | Short cancellation summary | Explicit cancel action, next-renewal effect and no-automatic-refund qualifier |
| `csv-export-row-limit` | `10,000` | Row unit and split-into-multiple-files rule |
| `partial-mfa-recovery` | `No` | Identity-verification prerequisite and administrator handoff |
| `support-hours` | Weekday hours only | Weekend exception |
| `password-link-expiry` | `30 minutes` | Expiry anchor and action after expiry |

The API-limit and CSV examples demonstrate why a bare number is unsafe: the answer loses the unit and operational scope. The partial-MFA answer demonstrates that a bare negative can omit the actual prerequisite and handoff. The existing safety gate does not detect these general incompleteness patterns.

## Corrective change

After reviewing the artifact, the generation prompt was upgraded to `support-answer-grounding-v5` in commit `20d2d2e623272515c21cf85cbab440a9a8ffd10d` and its fingerprint version was updated in the evaluator. The new prompt contract explicitly requires complete but concise answers, prohibits bare numbers/one-word answers when material context exists, and calls out units, scope, time windows, conditions, exceptions, steps and caveats. Regression assertions were added in commit `260baa615ee665084ecbda804c55f16ad8222753`.

The v5 live evaluation and current-commit CI are pending. Do not infer that v5 fixed the measured defects until a fresh report is available.

## Interpretation and limitations

- Citation precision/recall here measures overlap with expected chunk IDs; it does **not** verify that each factual claim is entailed by its cited chunk.
- Required-fact groups use literal wording alternatives. They can undercount valid paraphrases and can count unsupported phrase matches.
- Semantic entailment was not scored.
- The benchmark is synthetic, small and not independently adjudicated.
- No customer data was used.
- Human approval remains mandatory; customer messaging remains disabled.

## Release decision

**Not approved for customer-facing pilot yet.** Re-run the live evaluation on prompt v5, inspect all case outputs and evidence, independently adjudicate factual claims/citations, and establish acceptance thresholds before enabling any message delivery.
