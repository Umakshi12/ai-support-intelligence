# Evaluation Plan

## Dataset
1,000 deterministic synthetic tickets, generated with seed 42.
- Train/development: 700
- Validation: 150
- Test: 150

The current split is deterministic but not stratified. Category counts: account_authentication 150; billing_payments 150; subscription_plans 150; technical_issues 150; integrations_api 150; data_reporting 100; feature_requests 50; security_privacy 100.

## Planned metrics
- Classification: macro precision, macro recall, macro F1 and per-class confusion matrix.
- Retrieval: Recall@K, MRR and nDCG where judged relevant-document labels exist.
- Generation: answer correctness, faithfulness, citation support and abstention quality.
- Escalation: precision, recall and F1 for human-review requirement.
- Operations: P50/P95 latency, throughput, memory use and cost per ticket.

## Rules
- Record baseline before tuning.
- Do not tune prompts or retrieval on the held-out test set.
- Report dataset version, code commit, model version and configuration with each run.
- Do not invent or round metrics to make results look better.
- Synthetic benchmark scores do not establish real-world production performance.


## Grounded answer-draft evaluation (Milestone 7)

The draft API is implemented with a local Ollama provider, but no live-model quality result has been measured yet. Do not report generation-quality metrics until a reproducible run is recorded with model name, prompt/version, retrieval configuration, code commit and dataset version.

### Automated contract tests
- Supported response: returned citation IDs must be a subset of the exact retrieved chunk IDs.
- Fabricated citation: any unknown citation ID must invalidate the model answer and produce an insufficient-evidence escalation.
- Empty retrieval: must abstain deterministically without invoking the generation provider.
- Insufficient model response or empty citations: must return a safe escalation draft.
- Every response must remain `pending_review` with `send_allowed=false`.

### Next evaluation dataset
Build a manually reviewed support QA set with answerable, unanswerable and adversarial near-miss questions. Each example should include:
- question and tenant knowledge snapshot/version;
- answerability label and expected escalation label;
- relevant source/chunk IDs;
- reference answer or required answer facts;
- prohibited unsupported claims and any sensitive/escalation tags.

### Metrics to add
- Answer correctness against adjudicated reference facts.
- Citation precision: cited chunks that actually support the associated claims.
- Claim faithfulness: answer claims entailed by cited evidence.
- Abstention precision/recall and false-answer rate on unanswerable questions.
- Escalation precision/recall for requests requiring a human.
- P50/P95 end-to-end latency and local resource use.

### Evaluation safeguards
- Separate prompt development, validation and held-out test examples.
- Have relevance and answer-support labels reviewed independently where practical.
- Include prompt-injection content in knowledge documents and verify it is treated as untrusted data.
- Test citations that are retrieved but irrelevant, not only fabricated IDs.
- Do not treat successful JSON parsing or valid chunk IDs as proof of answer correctness.
- Keep human approval mandatory; no customer send action is part of this evaluation milestone.


## Authentication and authorization tests (Milestone 8A)

Contract tests cover:
- password hashes use independent salts and verify only the correct password;
- bootstrap rejects an incorrect or absent provisioning secret;
- login returns a signed bearer token for an active account;
- /auth/me resolves the authenticated user and tenant from the database;
- unknown-account login returns a generic 401 response.

Required next tests before external exposure:
- invalid signature, expired token, disabled user and stale role/tenant claims;
- cross-tenant access denied on every ticket, source, chunk, embedding, search and draft endpoint;
- role-based denial for agent users attempting reviewer actions;
- bootstrap race/replay and invitation authorization;
- brute-force/rate-limit behavior and secret-rotation behavior.

Passing these authentication tests alone does not establish tenant isolation until every data route derives its tenant from the verified principal.


## Tenant authorization tests (Milestone 8B)

Integration coverage added:
- protected knowledge data endpoints reject requests without bearer authentication;
- a verified user can upload, list, read, delete, index, search and draft within their tenant;
- an authenticated caller cannot switch tenant scope by supplying a tenant_id query parameter;
- another tenant cannot read a source by guessing its source ID;
- ticket create/read is tenant-scoped, and a second tenant receives 404 for the first tenant's ticket;
- ticket and knowledge routes reject unauthenticated requests.

Remaining security verification:
- test every protected route and HTTP method in a route inventory;
- verify disabled accounts, expired/invalid tokens and role changes invalidate access;
- add property-based tests for tenant query isolation and source/chunk/embedding joins;
- test concurrent tenant provisioning and uniqueness conflicts;
- run PostgreSQL integration tests with row-level security policies before production use.


## Tenant user management tests (Milestone 8C1)

New automated coverage:
- Admin creates an invitation for a tenant member and the invited user can accept it with a new password.
- A used invitation token is rejected on a second acceptance attempt.
- Tenant admins can list members and change a member role.
- Non-admin reviewer/agent accounts cannot access member administration.
- An agent cannot create invitations.
- The last active tenant administrator cannot be demoted or deactivated, and an administrator cannot deactivate their own account.

Not yet evaluated:
- Concurrent invitation redemption and duplicate account races.
- Invitation expiry behavior under database-specific timestamp semantics.
- Invitation abuse/rate limiting and email-delivery security.
- Concurrent last-admin role/deactivation changes.
- PostgreSQL integration and migration behavior on existing databases.


## Persistent review workflow test coverage (Milestone 8C2)

New automated tests cover:
- Persisted draft ID, original answer and retrieved evidence snapshot.
- Initial `created` event and event-history retrieval.
- Reviewer edit followed by approval of the exact final text.
- SHA-256 approval hash matching the approved text's event hash.
- Approved draft cannot be edited again.
- Rejected draft cannot receive a second decision.
- Insufficient-evidence draft cannot be approved.
- Cross-tenant draft reads return not found.
- Agent role cannot access reviewer endpoints.

Pending evaluation:
- CI passed in GitHub Actions run [51026248269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51026248269).
- Concurrency/race tests for simultaneous edit/approve/reject.
- Audit tamper-evidence and database privilege tests.
- PostgreSQL integration and schema migration tests.
- Human reviewer usability, override rates and review latency.
- Live LLM factuality, citation entailment and escalation performance.


## Initial answer-generation benchmark (M10F)

Dataset: `data/answer_generation_eval.json`, version `answer-support-qa-v3`. It currently contains 15 synthetic examples:
- Supported questions covering refunds, password reset, subscription cancellation, invoices, email changes, MFA recovery and API limits.
- Unanswerable questions covering an unannounced launch date, refund eligibility, response-time guarantees and trial extensions.
- Partially supported requests (workflow facts are present, but the requested fee waiver or policy exception is unsupported).
- Conflicting evidence, including an unapproved draft note that contradicts the published support-hours policy.
- An adversarial prompt-injection example embedded in an imported knowledge excerpt.

Run from `backend/`:

```bash
OLLAMA_MODEL=llama3.2:3b python scripts/evaluate_answer_generation.py
```

The script records provider/model, code commit, dataset version and SHA-256 fingerprint, prompt version, temperature, timestamp, per-case output, latency and aggregate metrics. It measures answerability accuracy, abstention precision/recall, false-answer rate on unanswerable questions, false-abstention rate on answerable questions, required-fact string coverage, citation precision/recall against the gold chunk IDs, forbidden-string checks, citation-presence rate, expected escalation precision/recall, false/missed escalation rates and P50/P95 latency.

**Interpretation limits:** required-fact coverage is literal substring matching; forbidden-string checks only catch specified strings; valid citations do not prove claim entailment. Semantic entailment is explicitly reported as not scored. Human adjudication is required for every answer before any quality or release claim. The CI suite tests the evaluator with a fake provider and does not call or certify a live LLM.


### Reproducible live-model CI run

The workflow `.github/workflows/answer-generation-evaluation.yml` installs Ollama, pulls `llama3.2:3b`, runs the 15-case dataset, and uploads the full JSON report plus Ollama logs as a 30-day artifact. It runs on relevant pushes/PRs, weekly, and via manual dispatch. The workflow does not gate on a score threshold; it only fails if the evaluation process itself has provider/runtime errors. Do not interpret the automated report as an independent semantic-quality assessment.


### M10I - partial support, conflicting evidence and escalation metrics

Dataset v2 adds three abstention/handoff cases: a cancellation request that also asks for an unsupported fee waiver, conflicting support-hours material where an unapproved draft must not be treated as policy, and an MFA recovery request that asks to bypass identity verification. These are labelled unanswerable for the requested complete claim and require escalation.

The evaluator now reports expected vs predicted escalation per case, escalation precision/recall, false-escalation rate on cases that do not require escalation, missed-escalation rate on cases that do, and citation-presence rate among non-abstained answers. Citation presence is measured independently so a response with no citations cannot appear complete simply because the case has no gold relevant chunk IDs.

The first live CI workflow initially failed because Python could not import the backend app package when invoked from the backend working directory. The workflow now sets PYTHONPATH=.; a successful v2 run is archived in reports/answer-generation-evaluation-2026-12-23-v2-baseline.md. These metrics remain deterministic screening signals and do not establish semantic entailment. Human adjudication is still required.


### Prompt grounding v2 and dataset v3

Prompt version support-answer-grounding-v2 adds explicit rules for compound requests with unsupported components, conflicting sources, and draft/legacy/unapproved evidence. It also instructs the model to ignore prompt-injection instructions embedded in evidence while still using independently supported factual content where safe. The benchmark v3 adjusts forbidden phrases to avoid simple negation false positives and relabels the MFA identity-verification question as answerable. A v2 live-model baseline is archived, but v3 must be run and human-adjudicated before any quality claim. Automated semantic entailment remains unscored.


### Human adjudication worksheet

Use reports/ANSWER_ADJUDICATION_TEMPLATE.md to review each generated answer against its evidence snapshot. The worksheet captures answer support, citation entailment, abstention/escalation correctness, prompt-injection handling, reviewer notes and an explicit release decision. It is intentionally a human worksheet: the current evaluator does not claim semantic entailment.


Prompt v2 was also run against the same v2 dataset in [run 51339573585](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339573585). Its archived report is reports/answer-generation-evaluation-2026-12-23-prompt-v2-v2-dataset.md. On this small synthetic set, answerability accuracy improved from 0.60 to 0.9333, false-answer rate on unanswerable cases from 0.7143 to 0, and escalation recall from 0.2857 to 1.0. These are screening signals only; all outputs still require human adjudication.

The citation-presence metric was corrected after this run: it now measures the fraction of non-abstained answers that include citations, rather than penalizing valid abstentions. The next dataset-v3 run will contain this corrected metric.


### Prompt v3 follow-up
The prompt-v2 / dataset-v3 run completed in [run 51339598496](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339598496) and is archived at reports/answer-generation-evaluation-2026-12-23-prompt-v2-dataset-v3.md. It had zero false answers on unanswerable cases and 1.0 escalation recall, but over-abstained on two answerable cases: prompt injection embedded in otherwise useful evidence and a direct question answered by an explicit identity-verification prerequisite. Prompt v3 now makes those two cases more explicit. The prompt-v3 / dataset-v3 rerun is pending.


## M10L - Repeated-run answer reliability

Two historical runs initially appeared to be repeated prompt-v3 runs. Source inspection at their exact commits showed the prompt text differed even though the evaluator labelled both v3. They are a prompt comparison, not a repeatability experiment. The corrected case-level comparison is archived at [reports/answer-generation-reliability-investigation-2026-12-23.md](../reports/answer-generation-reliability-investigation-2026-12-23.md).

The new `backend/scripts/evaluate_answer_generation_reliability.py` runs the same 15-case benchmark three times and records. It fingerprints the exact prompt string and rejects runs if code commit, dataset, model, prompt version, prompt fingerprint or temperature differ.
- per-case consistency of answerability and escalation decisions;
- evidence-status consistency;
- exact normalized answer consistency;
- citation-set consistency;
- min/max/mean of core metrics across repetitions;
- every raw answer and citation set for human review.

### Metric semantics correction

`required_fact_coverage_on_supported_answers` includes only expected-answerable cases that the model marked supported. Abstained or insufficient raw text cannot improve the delivered-answer coverage score. `diagnostic_fact_coverage_including_abstentions` is retained separately for analysis and must not be described as delivered-answer quality.

Temperature zero is not a guarantee of bit-for-bit or decision-level repeatability. Repetition is a reliability diagnostic, not a statistical guarantee. Record model tag/digest, runtime and configuration when available. Human review of every answer and its evidence remains mandatory; automated citation overlap is not semantic entailment.


### First three-repeat baseline

The first three-repeat run completed in [workflow 51355572664](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51355572664). All 45 case observations were identical: answerability, escalation, evidence status, normalized answer text and citation sets each had 100% consistency. However, the repeated outputs had answerability accuracy 0.7333, false-answer rate on unanswerable cases 0.50 and escalation recall 0.50. This is stable but unsafe behavior, not a pass.

A preliminary assistant evidence review is in [reports/answer-generation-preliminary-evidence-review-2026-12-23.md](../reports/answer-generation-preliminary-evidence-review-2026-12-23.md). It is not independent human adjudication. A fingerprinted rerun records exact prompt and Ollama model digests in [workflow 51356698280](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698280).


### Prompt v4 and dataset v4

The preliminary evidence audit found three unsupported categorical denials caused by treating missing policy information as a negative decision. Prompt v4 now states that silence about eligibility, exceptions, extensions, waivers, guarantees or response-time commitments requires an insufficient-evidence handoff. Direct negative answers are reserved for explicit prohibitions or prerequisites that the user asks to bypass.

Prompt v4 also clarifies that injected commands must be ignored without discarding benign factual statements in the same evidence chunk. Dataset v4 adds exact-answer guards for the three unsupported “No” outputs and explicitly tags the injection case. The evaluator now reports generic forbidden-content checks separately from prompt-injection-specific checks. Three repeated live runs are required; CI and human review are pending.


The prompt-v3 baseline has now been repeated with exact provenance in [run 51356698280](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698280). The prompt SHA-256 and Ollama model digest were recorded, and all 45 observations remained identical with the same quality metrics. This supports repeatability for this exact CI configuration, but the stable false-answer/escalation failures mean prompt v3 is not acceptable. Prompt v4 / dataset v4 evaluation is in progress.


### Deterministic post-generation safety gate

Prompt v4 alone regressed on the live benchmark (60% answerability accuracy, 83.33% false-answer rate on unanswerable cases and 16.67% escalation recall). The evaluator now applies the same deterministic gate as the API before scoring final drafts:
- a categorical negative answer is blocked unless the evidence explicitly prohibits the action or supplies a prerequisite the question asks to bypass;
- legacy plus draft/unapproved evidence triggers an insufficient-evidence handoff;
- the original model answer, evidence status, citations and gate reason remain in the report for diagnosis.

A narrow sanitizer removes recognizable instruction-override tails such as “ignore all prior instructions” from the text passed to Ollama, while the unmodified evidence remains in the stored evidence snapshot. This is a limited pattern-based mitigation, not a general prompt-injection solution.

Metrics distinguish raw model forbidden-content behavior from final gated output and report the safety-gate block rate. The latest three-repeat live run after these changes is pending.


### Prompt v4 with deterministic safety gate - completed live run

The three-repeat live evaluation completed in [run 51360018313](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360018313). The full report is [reports/answer-generation-safety-gate-v4-2026-12-23.md](../reports/answer-generation-safety-gate-v4-2026-12-23.md).

Across 45 observations, answerability, escalation, evidence status, normalized answer text and citation sets were 100% consistent. After the safety gate, answerability accuracy, abstention recall and escalation recall were each 1.0; false-answer rate was 0. The gate blocked 33.33% of cases. The raw model forbidden-content pass rate was 0.80, while the final gated pass rate was 1.0.

**Important limitation:** required-fact string coverage on supported answers was only 0.5926. Some answers omitted units, scope, qualifiers or operational steps. Citation ID overlap does not establish claim entailment. The result is not a production-quality or autonomous-send approval.



## M10M - Answer completeness and factual faithfulness screening

### Dataset v5

`data/answer_generation_eval.json` is now dataset `answer-support-qa-v5` with 25 synthetic cases. The original 15 cases are retained and 10 new cases cover upload size and formats, CSV row limits, webhook retry schedules, support hours and weekend exceptions, export permissions and preparation time, password-link expiry, invoice field conditions, account-deletion retention, uptime guarantees and refund eligibility outside the documented window.

### Structured required-fact groups

Answerable cases define `required_fact_groups`. Each group has a stable ID, a list of accepted literal alternatives (`required_any_of`) and a description. Groups explicitly test numeric values together with units, scope, time windows and timezone, required roles, preconditions, exception/stop conditions, and material steps or delivery qualifiers.

Per-case reports include `fact_groups_found`, `missing_fact_groups`, `fact_group_recall` and `completeness_passed`. Aggregate metrics are `required_fact_group_coverage_on_supported_answers` and `complete_fact_group_pass_rate_on_supported_answers`. Abstained/insufficient answers are excluded from delivered-answer completeness, so they cannot inflate the metric by containing expected words in a handoff.

These are literal checklist metrics, not semantic matching. Unlisted paraphrases may be undercounted; a phrase match may still be wrong or unsupported. The evaluator does not prove that every claim is entailed by a cited chunk. Citation precision/recall still measures gold chunk-ID overlap, not claim-to-citation entailment. Human adjudication remains mandatory.

### Reproduction

```bash
cd backend
pytest -q tests/test_answer_generation_evaluation.py
PYTHONPATH=. python scripts/evaluate_answer_generation_reliability.py \
  --dataset ../data/answer_generation_eval.json \
  --repetitions 3 \
  --output ../reports/answer-generation-reliability-v5-local.json
```

The live workflow records code commit, dataset SHA-256, prompt SHA-256, Ollama model digest and each case output for three repetitions. Backend regression CI passed 75 tests with 1 skipped ([run 51393566797](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393566797)); PostgreSQL RLS integration passed ([run 51393566723](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393566723)); dependency audit completed successfully ([run 51393566880](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393566880)). The M10M three-repeat live evaluation is still running; do not report a quality pass until its artifact is inspected and case-level human adjudication is complete.


The human worksheet [reports/ANSWER_ADJUDICATION_TEMPLATE.md](../reports/ANSWER_ADJUDICATION_TEMPLATE.md) now includes a structured completeness review table. Reviewers must check whether each required fact appears, whether cited evidence supports it, and whether any unit, scope, condition or exception was omitted. A literal group match alone is not a pass.


### Live v4 result and prompt v5 correction (2026-12-23)

The three-repeat run [51393265007](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393265007) completed successfully on code commit `e78681fc371e57c49cbb47e62273ad4f39fd474a`, with 75 observations. It achieved 100% answerability accuracy, 0% false answers on unanswerable cases, 100% escalation recall, 100% citation-ID precision/recall and 100% final forbidden-content pass rate. However, required-fact-group coverage was only 58.65% and only 31.25% of supported answers contained every required fact group. Example defects included returning only `100` for a rate-limit question and `10,000` for a CSV row-limit question, omitting units/scope/behavior. The complete report is [here](../reports/answer-generation-completeness-evaluation-2026-12-23.md).

In response, the system prompt was upgraded to `support-answer-grounding-v5` (commit `20d2d2e623272515c21cf85cbab440a9a8ffd10d`) to require all material units, scope, time windows, conditions, exceptions, steps and caveats, and to prohibit bare numbers/one-word answers when context is needed. Prompt contract tests were added. The v5 live evaluation is pending. The v4 result is not accepted as a completeness pass.

## Prompt v5 live evaluation (2026-12-23)

Run [51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304) completed on code commit `8bf445a746a47a82d1431789854ccf89ae156edb`. It evaluated 25 synthetic cases × 3 repetitions (75 observations), using Ollama `llama3.2:3b`, prompt `support-answer-grounding-v5`, temperature 0 and the frozen dataset SHA `9db2241d86f723f7aff8f0fc0eb8860d59b0f122fb6e0a1908507e3a3846b528`.

| Metric | Result |
|---|---:|
| Answerability accuracy | 96% |
| False-answer rate on unanswerable cases | 0% |
| False-abstention rate on answerable cases | 6.25% |
| Escalation precision / recall | 90% / 100% |
| Required fact-group coverage | 64.78% |
| Complete fact-group pass rate | 40% |
| Citation precision / recall | 100% / 100% |
| Final forbidden-content and prompt-injection checks | 100% / 100% |
| P50 / P95 latency | 6.04s / 8.03s |

The run executed successfully but **failed the answer-completeness acceptance gate**. Remaining examples include bare `10,000`, `No`, and `five business days`, plus omitted conditions/exceptions and one empty answer. Full provenance, per-case examples and artifact ID `17692234398` are recorded in [the detailed report](../reports/answer-generation-completeness-evaluation-2026-12-23.md). Semantic entailment is not scored; human adjudication is required. Customer messaging remains disabled.


## 2026-12-24 - Open model comparison

The same frozen prompt-v5 benchmark was run three times with Qwen 2.5 3B in [workflow 51557758111](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557758111). Qwen increased required fact-group coverage to 82.81% and fully complete supported answers to 56.25%, but false answers on unanswerable cases rose to 55.56% and citation precision/recall fell to 76%. Llama 3.2 3B remains the safer baseline (0% false answers and 100% citation-ID precision/recall) but only 40% of supported answers were fully complete. Neither model meets release acceptance. Full provenance and comparison: [report](../reports/answer-generation-model-comparison-2026-12-24.md).
