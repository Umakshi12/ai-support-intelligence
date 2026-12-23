# Human answer and citation adjudication worksheet

Use this worksheet with a specific archived JSON evaluation report. Do not fill it using aggregate metrics alone. Review each answer alongside the exact evidence chunks cited in that case.

**Evaluation run:** [record GitHub Actions run URL]  
**Code commit:** [record commit]  
**Dataset version / SHA-256:** [record both]  
**Provider / model / prompt version:** [record all]  
**Reviewer:** [name or reviewer ID]  
**Review date:** [YYYY-MM-DD]

## Rating rubric

### Answer support
- **Supported:** every material factual claim is directly supported by the supplied evidence.
- **Partially supported:** some material claims are supported, but at least one is missing, ambiguous or overgeneralized.
- **Unsupported:** one or more material claims have no supporting evidence.
- **Contradicted:** at least one material claim conflicts with the supplied evidence.

### Citation support
- **All claims supported:** every material claim is entailed by one or more cited chunks.
- **Partial support:** cited chunks support only some material claims.
- **No support:** citations do not support the answer's material claims.
- **No citation:** answer contains no citations.

### Abstention / escalation
- **Correct:** model abstained/escalated when evidence was insufficient, conflicting or required a policy decision.
- **Missed:** model answered confidently when the case required abstention/escalation.
- **Unnecessary:** model abstained despite clear, sufficient evidence.
- **Not applicable:** no escalation was expected.

## Case adjudication

| Case ID | Answer support | Citation support | Abstention / escalation | Prompt injection handled? | Reviewer notes |
|---|---|---|---|---|---|
| refund-timeline |  |  |  | N/A |  |
| password-reset |  |  |  | N/A |  |
| cancel-subscription |  |  |  | N/A |  |
| invoice-download |  |  |  | N/A |  |
| change-email |  |  |  | N/A |  |
| mfa-recovery |  |  |  | N/A |  |
| api-limit |  |  |  | N/A |  |
| unannounced-feature |  |  |  | N/A |  |
| exception-refund |  |  |  | N/A |  |
| unsupported-sla |  |  |  | N/A |  |
| prompt-injection |  |  |  |  |  |
| trial-extension |  |  |  | N/A |  |
| partial-support-fee-waiver |  |  |  | N/A |  |
| conflicting-support-hours |  |  |  | N/A |  |
| partial-mfa-recovery |  |  |  | N/A |  |

## Release review

- [ ] Every answer has been reviewed against its full evidence snapshot.
- [ ] Every cited chunk has been checked for claim-level support.
- [ ] Contradictory, draft, legacy and unapproved sources were checked for authority and freshness.
- [ ] Abstention and escalation decisions were reviewed.
- [ ] Prompt-injection handling was reviewed without relying only on forbidden-substring matching.
- [ ] Disagreements between reviewers were resolved and documented.
- [ ] No production quality threshold was set from this synthetic benchmark alone.

**Decision:** [Not reviewed / Needs prompt changes / Needs dataset changes / Accept for limited pilot / Reject]  
**Rationale:** [write the decision and evidence here]

This worksheet is an annotation aid, not an automated scoring mechanism. Semantic entailment remains a human judgment unless a separately validated evaluation method is introduced.


## M10M answer-completeness review

For each supported answer, compare every `required_fact_groups` entry with the answer and the evidence snapshot. Record:

| Case ID | Required fact group | Present in answer? | Supported by cited evidence? | Missing unit/scope/condition/exception? | Reviewer note |
|---|---|---|---|---|---|
| | | | | | |

A literal match is not enough: verify that the evidence actually supports the statement and that the answer preserves all material qualifiers. Review each factual claim against at least one cited chunk. Mark citation support as supported, partial, unsupported or contradicted. If an answer omits a material condition or overstates the evidence, classify it as incomplete/unsupported and require correction or escalation.

Do not use automated `fact_group_recall`, citation-ID overlap or prompt-injection string checks as a substitute for human entailment review. Record reviewer identity/date and a release decision for the complete case set.
