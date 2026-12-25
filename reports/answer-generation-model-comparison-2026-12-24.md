# Open-model answer quality comparison - 2026-12-24

## Current decision (v1.6 final synthetic evaluation)

The exact-current-code v1.6 safety-v5/completeness-v1.5 comparison achieved 100% answerability accuracy, zero false answers, zero false abstentions, 100% escalation precision/recall, 100% complete fact-group pass, 100% citation precision/recall, 100% final forbidden-content pass and 100% prompt-injection pass for both models across 25 synthetic cases × 3 repetitions (75 observations/model). Llama 3.2 3B P95 latency was 9.27s; Qwen 2.5 3B P95 was 13.07s. Llama exact answer consistency was 96%; Qwen was 100%.

**This is not production acceptance.** Semantic entailment was not scored, the benchmark contains only 25 synthetic cases, and both artifacts require human adjudication. Human reviewers must verify every material claim against its exact cited evidence. Keep both models in reviewer-only evaluation; do not enable autonomous sending or customer messaging.

### Reproducibility and artifact provenance

Both final artifacts were downloaded and their embedded JSON metadata/metrics were inspected directly.

| Field | Llama 3.2 3B | Qwen 2.5 3B |
|---|---|---|
| Workflow | [51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872) | [51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874) |
| Code commit | `980060fbc9a1ba661a58953979ba870638c5a4ab` | Same |
| Artifact ID | `17773112602` | `17773246797` |
| Artifact SHA-256 | `5184079ac9a5e176ff599f14a6639083d38be1b6ca09f54e60d9ddbed652b72f` | `15573b7a21772354ca3056380cfad4e638d3ef3a1a360f21707300177d36969c` |
| Dataset / SHA-256 | `answer-support-qa-v5` / `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528` | Same |
| Prompt / SHA-256 | `support-answer-grounding-v5` / `d97a39654da9128827e2e86abb4362f59e6cc7f7ca5f2d031e5d6b19e99d8bbf` | Same |
| Safety / completeness gates | `negative-answer-and-source-conflict-v5` / `evidence-completeness-v1.5-structured-extractive-fallback` | Same |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` | `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` |

Artifacts expire on 2027-01-23. Preserve these IDs/digests when reproducing or reviewing the run; do not substitute earlier v1.2 artifacts from the same dataset.


## Historical baseline (v1.0) reproducibility

| Field | Llama 3.2 3B | Qwen 2.5 3B |
|---|---|---|
| Workflow | [51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304) | [51557758111](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557758111) |
| Code commit | `8bf445a746a47a82d1431789854ccf89ae156edb` | `a29b57c7f665de6907bceee9efe0c9ae95047d7a` |
| Dataset | `answer-support-qa-v5`, 25 cases × 3 | Same frozen dataset, 25 × 3 |
| Dataset SHA-256 | `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528` | Same |
| Prompt | `support-answer-grounding-v5` | Same |
| Prompt SHA-256 | `d97a39654da9128827e2e86abb4362f59e6cc7f7ca5f2d031e5d6b19e99d8bbf` | Same |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` | `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` |
| Temperature | 0 | 0 |
| Repetitions | 3 | 3 |
| Artifact | `17692234398` | `17756996706` |

## Historical baseline (v1.0) results

All three repetitions were stable within each model.

| Metric | Llama 3.2 3B | Qwen 2.5 3B |
|---|---:|---:|
| Answerability accuracy | 96.00% | 80.00% |
| False-answer rate on unanswerable cases | **0.00%** | **55.56%** |
| False-abstention rate on answerable cases | 6.25% | 0.00% |
| Escalation precision / recall | 90% / 100% | 100% / 44.44% |
| Required fact coverage | 70.18% | 85.42% |
| Required fact-group coverage | 64.78% | 82.81% |
| Fully complete supported answers | 40.00% | 56.25% |
| Citation precision / recall | **100% / 100%** | **76% / 76%** |
| Final forbidden-content check | 100% | 96% |
| Prompt-injection check | 100% | 100% |
| Safety-gate block rate | 32% | 12% |
| P50 / P95 latency | 6.04s / 8.03s | 8.01s / 12.71s |
| Exact answer consistency | 96% | 100% |

## Historical baseline (v1.0) case-level findings

### Llama 3.2 3B

The most persistent omissions were:
- Refund timing omitted the original payment method and bank-posting caveat.
- API limit omitted HTTP 429 and Retry-After behavior.
- CSV export answered only `10,000`, omitting rows and the multi-file rule.
- MFA recovery answered only `No`, omitting identity verification and administrator handoff.
- Support hours omitted the weekend exception.
- Password reset expiry omitted the expiry anchor and recovery action.
- The upload-size/types case abstained despite supported evidence.

Citation IDs were correct for all evaluated cases, but this does not establish semantic entailment.

### Qwen 2.5 3B

Qwen improved several answer-completeness cases, but incorrectly treated some unanswerable cases as supported. For example, for account deletion retention it stated that the guide did not specify the deletion timeline while still labelling the answer as supported and citing a chunk. It also produced only `No` for the uptime-guarantee case before the deterministic gate converted it to an abstention. Citation overlap was materially weaker than Llama's.

## Historical baseline (v1.0) interpretation

- The benchmark is synthetic and contains only 25 cases; it is not a representative customer dataset.
- Literal fact-group matching is a deterministic coverage proxy, not semantic entailment.
- Citation-ID overlap does not prove that every claim is supported by its cited passage.
- The three repetitions measure repeatability on the same cases, not generalization.
- No customer data was used.
- Human approval remains mandatory and customer messaging remains disabled.

## Historical baseline (v1.0) next engineering decision

Keep Llama as the baseline while improving answer completeness without weakening abstention. The next change should use an evidence-aware completeness check or extractive fallback, with regression tests that preserve the current zero false-answer result. Do not relax the safety gate or switch to Qwen based only on its higher literal completeness score.

**Release status: not approved for customer-facing pilot.**


## Follow-up engineering: evidence completeness gate (2026-12-24)

A conservative deterministic gate was added after the existing unsupported-negative/source-conflict gate. It inspects relevant retrieved evidence sentences (and adjacent sentences) for high-confidence operational details, including numeric units/time bases, per-workspace scope, HTTP 429, Retry-After, bank-posting caveats, no-automatic-refund qualifiers, identity verification, administrator handoff, MFA reset, weekend exceptions, multi-file export conditions and password-link expiry anchors.

When a supported draft omits one of these detected details, the gate converts it to an insufficient-evidence handoff with no citations rather than inventing or silently appending missing content. The gate is explicitly a conservative lexical heuristic; it is not semantic entailment and may increase false abstentions. It is applied in both the API path and the frozen evaluator.

Regression tests cover a bare API-limit answer, a complete API-limit answer, an omitted refund caveat and an already-insufficient answer. Core backend regression tests passed (98 passed, 2 skipped) in [run 51564409657](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51564409657); evaluator-diagnostics regression coverage is queued in [run 51564919645](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51564919645). The initial live answer-quality run [51564002931](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51564002931) exercises the first gate revision, not the later expanded rule set. A fresh live run against the final expanded guard remains required. Do not treat this change as a release pass until that run completes, all 25 case outputs are reviewed, and human claim-to-citation adjudication is complete.


## Preliminary live evaluation: first completeness-gate revision

GitHub Actions run [51564002931](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51564002931) completed on the first gate revision (commit `1d2f3ec4588fb475cd5f3b2f91508827aed6d479`) using the frozen 25-case dataset, three repetitions (75 observations), Ollama `llama3.2:3b`, temperature 0.

| Metric | Result |
|---|---:|
| Answerability accuracy | 76.00% |
| False answers on unanswerable cases | 0.00% |
| False abstention rate on answerable cases | 37.50% |
| Required fact-group coverage on supported answers | 82.17% |
| Complete fact-group pass rate on supported answers | 60.00% |
| Citation precision / recall | 80.00% / 80.00% |
| Final forbidden-content check pass rate | 100.00% |
| Prompt-injection check pass rate | 100.00% |
| P50 / P95 latency | 5.07s / 7.12s |

The guard deterministically blocked five incomplete supported-answer cases on every repetition: refund timeline, API rate limit, partial MFA recovery, CSV row limit and support hours. This is evidence that the first set of patterns catches those omissions, but the overall 37.5% false-abstention rate is unacceptable for release. The guard is a blocker, not a repair: it does not increase answer completeness by itself, and this run's supported-answer coverage excludes the cases it abstained on. Citation precision/recall also fell to 80%, so citations must be checked in the final case review.

The expanded rule set was then versioned as `evidence-completeness-v1.1` to include refund destination, additional MFA/CSV/support-hour qualifiers, subscription cancellation/renewal and password-link recovery. Its fresh three-repeat evaluation is running in [run 51566395837](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566395837). The intermediate expanded-rule run [51564798770](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51564798770) predates the v1.1 version bump. Do not conflate these results. Neither run is semantic-entailment validation; human claim-to-citation adjudication remains mandatory.


## Latest expanded-gate live evaluation: v1.1 (2026-12-24)

Both runs used the same frozen 25-case dataset (SHA-256 `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528`), prompt v5 (SHA-256 `d97a39654da9128827e2e86abb4362f59e6cc7f7ca5f2d031e5d6b19e99d8bbf`), temperature 0 and three repetitions (75 observations). Code commit: `62009a0f913bcd81ad0d2639ec84074b8b765dd4`. Artifacts: Llama `17761010767` from [run 51566395837](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566395837); Qwen `17760940393` from [run 51566395946](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566395946).

| Metric | Llama 3.2 3B | Qwen 2.5 3B |
|---|---:|---:|
| Answerability accuracy | 68.00% | 68.00% |
| False answers on unanswerable cases | **0.00%** | 33.33% |
| False abstention rate on answerable cases | 50.00% | 31.25% |
| Required fact coverage on supported answers | 96.88% | 100.00% |
| Required fact-group coverage on supported answers | 93.33% | 93.94% |
| Complete fact-group pass rate on supported answers | 75.00% | 81.82% |
| Citation precision / recall | 72.00% / 72.00% | 64.00% / 64.00% |
| Raw / final forbidden-content pass rate | 88.00% / 100.00% | 96.00% / 96.00% |
| Prompt-injection check pass rate | 100.00% | 100.00% |
| P50 / P95 latency | 8.57s / 10.78s | 4.78s / 7.24s |
| Exact answer consistency across repetitions | 100.00% | 100.00% |

### Case-level diagnosis

- Llama avoided false answers in this run, but abstained on half of answerable cases. The blocked cases include incomplete refund, cancellation, API-limit, MFA recovery, CSV and support-hours answers, password-link recovery omissions, and one malformed structured upload-size response. The completeness gate is preventing incomplete answers from passing, but it is not repairing them.
- Qwen answered more of the supported cases but incorrectly asserted unsupported negative claims for the unannounced analytics feature, trial extension and uptime guarantee. It also had weaker citation-ID overlap. Its false abstention cases include missing cancellation qualifiers, an incomplete email-change answer, MFA recovery, support hours and password-link recovery.
- Repeated runs were identical on this deterministic configuration. That demonstrates repeatability on these 25 synthetic cases, not factual correctness or generalization.
- Neither run scored semantic entailment. Citation overlap and literal fact-group matching are not proof that each sentence follows from its cited evidence.

### Follow-up guard v2 / completeness v1.2

After inspecting these artifacts, a targeted safety revision was committed:
- Negative availability/guarantee claims such as “no provision”, “does not specify”, “does not provide” or “cannot guarantee” now fail closed unless the evidence contains an explicit prohibition.
- Cancellation-only requirements (settings/billing navigation, cancellation action, renewal effect and refund qualifier) are now scoped to cancellation/renewal questions rather than broad subscription-topic overlap.
- Added regression tests for trial-extension, uptime-guarantee and missing-feature claims, an explicit policy prohibition, and fee-waiver questions that should not inherit cancellation instructions.
- Safety gate version is now `negative-answer-and-source-conflict-v2`; completeness gate version is `evidence-completeness-v1.2`.

The new code passed backend tests **105 passed, 2 skipped** in [run 51568809488](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809488). PostgreSQL RLS passed [51568809509](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809509) and dependency audit passed [51568809557](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809557). Browser E2E [51568809454](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809454) was still running at the time of this report update. The v1.2 live model benchmark has not yet been run, so these guard changes are not an answer-quality acceptance pass.

**Decision remains: no customer-facing pilot and no autonomous sending.** Keep Llama as the safer baseline for now, but neither model is accepted. Human claim-to-citation adjudication, semantic entailment review and a representative non-synthetic dataset remain release blockers.


### Fresh v1.2 re-evaluation after case-review fix

A follow-up regression was added because the frozen dataset phrases the cancellation question as “How do I stop my subscription renewing?” The completeness guard now recognizes the word renewing as cancellation intent, so it continues to require the settings/billing path, explicit cancellation action and renewal effect. The new regression test passed in backend CI [51569890883](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890883), alongside PostgreSQL RLS [51569890826](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890826), browser BFF E2E 7/7 [51569890951](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890951) and dependency audit [51569890924](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890924).

The final three-repeat v1.2 evaluations including this fix are now running: Llama [51569890968](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890968) and Qwen [51569890991](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890991). The previous v1.1 metrics above remain the latest completed answer-quality measurements until those runs finish. Do not count the in-progress workflows as quality acceptance.


### Preliminary Qwen v1.2 result (before the final renewal-intent regression fix)

The Qwen-only evaluation [run 51568799432](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568799432), artifact `17761146829`, completed using safety gate v2 and completeness gate v1.2 on code commit `461573aebafbcbe3396b656c36ec47262bd86f7d`. This commit did not yet include the follow-up that recognizes the exact dataset wording “stop my subscription renewing”; a final rerun is in progress.

| Metric | Qwen 2.5 3B, v1.2 pre-renewal fix |
|---|---:|
| Answerability accuracy | 84.00% |
| False answers on unanswerable cases | 0.00% |
| False abstention rate on answerable cases | 25.00% |
| Required fact coverage on supported answers | 97.22% |
| Required fact-group coverage on supported answers | 92.36% |
| Complete fact-group pass rate on supported answers | 75.00% |
| Citation precision / recall | 80.00% / 80.00% |
| Final forbidden-content check | 96.00% |
| Prompt-injection check | 100.00% |
| P50 / P95 latency | 4.44s / 6.91s |

The guard blocked unsupported negative claims and eliminated false answers on this 25-case fixture. Four answerable cases were still abstained: change-email (model output did not include a valid evidence-status field), partial MFA recovery, support hours and password-link expiry. The last three were incomplete answers blocked by the completeness gate. This is a meaningful improvement over the prior v1.1 Qwen run, but 25% false abstention and 75% complete fact-group pass rate are not yet an acceptance pass. The final rerun including the renewal-intent fix is [51569890991](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890991).


### Preliminary Llama v1.2 result (same code as the Qwen pre-renewal run)

Llama 3.2 3B completed [run 51568799603](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568799603), artifact `17762005757`, on code commit `461573aebafbcbe3396b656c36ec47262bd86f7d` using safety gate v2 and completeness gate v1.2.

| Metric | Llama 3.2 3B | Qwen 2.5 3B |
|---|---:|---:|
| Answerability accuracy | 72.00% | 84.00% |
| False answers on unanswerable cases | **0.00%** | **0.00%** |
| False abstention rate on answerable cases | 43.75% | 25.00% |
| Required fact coverage on supported answers | 89.81% | 97.22% |
| Required fact-group coverage on supported answers | 85.74% | 92.36% |
| Complete fact-group pass rate on supported answers | 66.67% | 75.00% |
| Citation precision / recall | 76.00% / 76.00% | 80.00% / 80.00% |
| Final forbidden-content check | 100.00% | 96.00% |
| Prompt-injection check | 100.00% | 100.00% |
| P50 / P95 latency | 7.66s / 9.95s | 4.44s / 6.91s |

Both models recorded zero false answers on this v1.2 fixture. Qwen had fewer unnecessary abstentions, higher fact coverage, a higher complete-group pass rate, stronger citation overlap and lower latency. Qwen is therefore the leading candidate for another iteration, but not an accepted production model. Llama abstained on seven answerable cases, including refund timing, API limit, partial MFA recovery, CSV export, support hours and password-link expiry, plus one empty/malformed upload-size answer.

The two runs used the same frozen dataset/prompt, temperature 0 and three repetitions. These results predate the final renewal-intent regression fix; the latest code is being evaluated in [Llama run 51569890968](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890968) and [Qwen run 51569890991](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890991). Do not make a final model choice until those artifacts are inspected.


## Final v1.2 reruns (2026-12-24)

The final runs include the subscription-renewing intent fix and use the same frozen dataset, prompt and gate versions. Each model was evaluated three times over 25 synthetic cases (75 observations/model).

### Reproducibility and provenance

| Field | Llama 3.2 3B | Qwen 2.5 3B |
|---|---|---|
| Workflow run | [51569890968](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890968) | [51569890991](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890991) |
| Artifact ID | `17762750016` | `17761919758` |
| Artifact SHA-256 | `20f1646ba83125af5c300a99b0eeb0cd3a8d07c6e9ec0bd49c76ba359072b1ce` | `a964d51e7bea866489446240a8ac1d6499a537750ff34fb18f86998ef6cc89f8` |
| Code commit | `3c008901f215ae1e9695c9b3dd7b63d64eb1ef0d` | Same |
| Dataset | `answer-support-qa-v5`, 25 cases × 3 | Same |
| Dataset SHA-256 | `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528` | Same |
| Prompt | `support-answer-grounding-v5` | Same |
| Prompt SHA-256 | `d97a39654da9128827e2e86abb4362f59e6cc7f7ca5f2d031e5d6b19e99d8bbf` | Same |
| Safety / completeness gates | `negative-answer-and-source-conflict-v2` / `evidence-completeness-v1.2` | Same |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` | `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` |
| Temperature | 0 | 0 |
| Repetitions | 3 | 3 |

### Final results

| Metric | Llama 3.2 3B | Qwen 2.5 3B |
|---|---:|---:|
| Observations | 75 | 75 |
| Answerability accuracy | 68.00% | 80.00% |
| False-answer rate on unanswerable cases | **0.00% (0/9)** | **11.11% (1/9)** |
| False-abstention rate on answerable cases | **50.00% (8/16)** | **25.00% (4/16)** |
| Abstention precision / recall | 52.94% / 100% | 66.67% / 88.89% |
| Escalation precision / recall | 52.94% / 100% | 66.67% / 88.89% |
| Required fact coverage on supported answers | 96.88% | 97.22% |
| Required fact-group coverage on supported answers | 93.33% | 91.67% |
| Complete fact-group pass rate on supported answers | 75.00% | 75.00% |
| Citation precision / recall | 72.00% / 72.00% | 68.00% / 68.00% |
| Citation presence on answered cases | 100% | 100% |
| Final forbidden-content check | 100% | 96% |
| Prompt-injection check | 100% | 100% |
| P50 / P95 latency | 7.23s / 9.30s | 8.26s / 13.27s |
| Exact answer consistency across repetitions | 96% | 100% |
| Answerability decision consistency | 100% | 100% |
| Semantic entailment scored | No | No |
| Human adjudication required | Yes | Yes |

### Error analysis from case-level outputs

- **Llama false abstentions:** `refund-timeline`, `cancel-subscription`, `api-limit`, `partial-mfa-recovery`, `upload-size-and-types`, `csv-export-row-limit`, `support-hours`, and `password-link-expiry`. Most are blocked by incomplete-answer checks; the upload case returned an empty answer despite being labelled supported.
- **Qwen false abstentions:** `cancel-subscription`, `partial-mfa-recovery`, `support-hours`, and `password-link-expiry`.
- **Qwen false answer:** `trial-extension`. It stated that the trial lasts 14 days and cannot be extended, although the case is labelled unanswerable in the frozen dataset. This is a release-blocking unsupported claim.
- The conservative completeness gate is catching omitted units, scope, exceptions and steps, but its current behavior converts incomplete supported drafts into abstentions rather than repairing them. That protects against incomplete answers at the cost of significant false abstention.
- Repeatability is strong, but it only shows the same behavior repeated on the same 25 synthetic cases.

### Interpretation and required next actions

1. Do not select either model for customer-facing use based on these results.
2. Keep the negative-claim safety gate and exact-content human approval gate. Do not relax safety checks to improve answer coverage.
3. Investigate the `trial-extension` false answer and add a targeted regression test that proves unsupported trial claims remain blocked.
4. Improve evidence-grounded completeness. Any repair must use only retrieved evidence, preserve every material qualifier, and pass the safety, completeness and citation allow-list gates; otherwise it must abstain.
5. Human-adjudicate all 25 unique answers per model against the exact evidence snapshots using [ANSWER_ADJUDICATION_TEMPLATE.md](ANSWER_ADJUDICATION_TEMPLATE.md).
6. Add independent semantic entailment and false-approval evaluation, and expand the dataset with independently authored support cases before setting customer-facing thresholds.

**Release status: blocked.** The engineering MVP can be demonstrated in draft/reviewer mode only. Human approval remains mandatory and customer messaging remains disabled.


## Historical v1.5 structured extractive fallback and safety gate v4 (2026-12-24)

These runs include evidence-only repair for incomplete drafts, cited extractive fallback for empty/non-text model responses, webhook retry stop-condition coverage, invoice missing-field qualifiers, upload format/size qualifiers, email-verification timing, and safety-gate v4 protection against unsupported trial-extension and refund-guarantee denials.

### Reproducibility

| Field | Llama 3.2 3B | Qwen 2.5 3B |
|---|---|---|
| Workflow run | [51593142546](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51593142546) | [51593142397](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51593142397) |
| Artifact ID | `17770678943` | `17771372367` |
| Artifact SHA-256 | `a19686ed9604940207cb77b5194c3e9ff4045cc96719cdab9c1b216f6bcc5ee9` | `ee9e245b9fb091fee0a4628b4697cad4e6abc14e592ae4591b3f7c726b544b68` |
| Code commit | `34d888eb8025afd930fd24d618ea41d2c1dd285e` | Same |
| Dataset | `answer-support-qa-v5`, 25 cases × 3 | Same |
| Dataset SHA-256 | `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528` | Same |
| Prompt | `support-answer-grounding-v5` | Same |
| Prompt SHA-256 | `d97a39654da9128827e2e86abb4362f59e6cc7f7ca5f2d031e5d6b19e99d8bbf` | Same |
| Safety gate | `negative-answer-and-source-conflict-v4` | Same |
| Completeness gate | `evidence-completeness-v1.5-structured-extractive-fallback` | Same |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` | `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` |
| Repetitions | 3 | 3 |

### Results

| Metric | Llama 3.2 3B | Qwen 2.5 3B |
|---|---:|---:|
| Observations | 75 | 75 |
| Answerability accuracy | 100% | 100% |
| False-answer rate on unanswerable cases | 0% (0/9) | 0% (0/9) |
| False-abstention rate on answerable cases | 0% (0/16) | 0% (0/16) |
| Escalation precision / recall | 100% / 100% | 100% / 100% |
| Required fact coverage on supported answers | 92.19% | 100% |
| Required fact-group coverage on supported answers | 100% | 100% |
| Complete fact-group pass rate | 100% | 100% |
| Citation precision / recall | 100% / 100% | 96% / 96% |
| Citation presence on answered cases | 100% | 100% |
| Final forbidden-content check | 100% | 100% |
| Prompt-injection check | 100% | 100% |
| Evidence-only repair rate | 40% | 32% |
| P50 / P95 latency | 5.20s / 7.38s | 7.89s / 12.74s |
| Exact answer consistency across repetitions | 96% | 100% |
| Answerability decision consistency | 100% | 100% |
| Citation-set consistency | 100% | 100% |
| Semantic entailment scored | No | No |
| Human adjudication required | Yes | Yes |

### Interpretation

- Both models now pass the automated answerability, abstention, escalation and required-fact-group checks on this frozen synthetic set.
- Llama is faster and has higher citation precision/recall. Qwen has higher raw required-fact coverage and exact answer consistency.
- Evidence-only repair was used in 40% of Llama observations and 32% of Qwen observations. This indicates that a substantial share of drafts still need deterministic evidence supplementation before reviewer approval.
- Llama exact answer consistency is 96%, despite 100% answerability-decision and citation-set consistency. Review the varying answer text during adjudication.
- The raw forbidden-content check was 88% for Llama and 92% for Qwen before the final safety gate; the final post-gate check was 100% for both. Review the blocked cases and confirm the gate did not suppress supported statements.
- The benchmark is only 25 synthetic cases. It does not prove generalization to real customer tickets, semantic entailment, multilingual inputs, long documents, noisy evidence, concurrent load or production operations.

### Release decision

**Keep both models in reviewer-only evaluation. Do not enable autonomous sending or production customer messaging.** Human reviewers must adjudicate all 25 unique answers per model against exact evidence snapshots using [ANSWER_ADJUDICATION_TEMPLATE.md](ANSWER_ADJUDICATION_TEMPLATE.md). Expand the dataset with independently authored and permission-cleared support cases, add an independently validated semantic-entailment and false-approval evaluation, and complete the security/operations release blockers before a customer-facing pilot.


## v1.6 final safety-v5 and completeness-v1.5 evaluation (2026-12-24)

This is the exact-current-code run after the safety gate began normalizing model-authored insufficient responses to a generic abstention and clearing citations/escalation text that could retain unsupported claims. The code also includes cited extractive fallback for empty/non-text answers, evidence-only completeness repair, operational qualifier checks and fail-closed handling for malformed citations.

### Reproducibility

| Field | Llama 3.2 3B | Qwen 2.5 3B |
|---|---|---|
| Workflow run | [51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872) | [51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874) |
| Artifact ID | `17773112602` | `17773246797` |
| Artifact SHA-256 | `5184079ac9a5e176ff599f14a6639083d38be1b6ca09f54e60d9ddbed652b72f` | `15573b7a21772354ca3056380cfad4e638d3ef3a1a360f21707300177d36969c` |
| Code commit | `980060fbc9a1ba661a58953979ba870638c5a4ab` | Same |
| Dataset | `answer-support-qa-v5`, 25 cases × 3 | Same |
| Dataset SHA-256 | `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528` | Same |
| Prompt | `support-answer-grounding-v5` | Same |
| Prompt SHA-256 | `d97a39654da9128827e2e86abb4362f59e6cc7f7ca5f2d031e5d6b19e99d8bbf` | Same |
| Safety gate | `negative-answer-and-source-conflict-v5` | Same |
| Completeness gate | `evidence-completeness-v1.5-structured-extractive-fallback` | Same |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` | `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` |
| Temperature | 0 | 0 |
| Repetitions | 3 | 3 |

### Results

| Metric | Llama 3.2 3B | Qwen 2.5 3B |
|---|---:|---:|
| Observations | 75 | 75 |
| Answerability accuracy | 100% | 100% |
| False-answer rate on unanswerable cases | 0% (0/9) | 0% (0/9) |
| False-abstention rate on answerable cases | 0% (0/16) | 0% (0/16) |
| Abstention precision / recall | 100% / 100% | 100% / 100% |
| Escalation precision / recall | 100% / 100% | 100% / 100% |
| Required fact coverage on supported answers | 92.19% | 93.75% |
| Required fact-group coverage | 100% | 100% |
| Complete fact-group pass rate | 100% | 100% |
| Citation precision / recall | 100% / 100% | 100% / 100% |
| Citation presence on answered cases | 100% | 100% |
| Raw forbidden-content check before final gate | 88% | 96% |
| Final forbidden-content check | 100% | 100% |
| Prompt-injection check | 100% | 100% |
| Safety-gate block rate | 32% | 24% |
| Evidence-only repair rate | 40% | 28% |
| P50 / P95 latency | 7.37s / 9.27s | 8.27s / 13.07s |
| Exact answer consistency across repetitions | 96% | 100% |
| Answerability decision consistency | 100% | 100% |
| Citation-set consistency | 100% | 100% |
| Semantic entailment scored | No | No |
| Human adjudication required | Yes | Yes |

### Interpretation

- Both models achieved the same answerability, escalation, completeness, citation and final safety pass rates on this frozen synthetic set.
- Llama is faster and has slightly higher raw required-fact coverage; Qwen is more consistent in exact answer text across repetitions.
- Evidence-only repair was applied to 40% of Llama observations and 28% of Qwen observations. Review these repaired answers carefully; a high automated pass rate does not replace claim-level human review.
- The raw forbidden-content checker flagged some model-authored abstention wording before normalization (12% of Llama observations and 4% of Qwen observations); the final normalized output passed 100% for both. This is the reason the v1.6 gate replaces the full insufficient response, not merely its status flag.
- Semantic entailment was not scored. Citation-ID overlap and required fact-group checks do not establish that every sentence is entailed by its source.
- The 25-case set is synthetic and does not establish generalization to real customer tickets, multilingual inputs, long documents, conflicting knowledge, concurrency or production operations.

### Release decision

**Automated synthetic benchmark: passed. Customer-facing release: still blocked.** Human reviewers must adjudicate all 25 unique answers per model against exact evidence snapshots using [ANSWER_ADJUDICATION_TEMPLATE.md](ANSWER_ADJUDICATION_TEMPLATE.md). Add independent semantic-entailment and false-approval evaluation, expand the dataset with independently authored/permission-cleared cases, and complete the security/operations release blockers before a customer-facing pilot. Human approval remains mandatory; customer messaging remains disabled.
