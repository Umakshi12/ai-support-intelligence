# Three-repeat prompt-v3 baseline - 23 December 2026

**Status:** Three repeated runs completed; current prompt is consistent but has systematic answer-quality failures. A second run with prompt and model fingerprints is pending.

## Reproducibility

| Field | Value |
|---|---|
| GitHub Actions run | [51355572664](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51355572664) |
| Code commit | `c7f663bad731d5f671825b57ddca3aeb8e62aae9` |
| Dataset | `answer-support-qa-v3` |
| Dataset SHA-256 | `a391199d988943b728939e1559311092e7d573f8fd8273f3ea6643c325fc0f6b` |
| Model tag | Ollama `llama3.2:3b` |
| Model digest | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` |
| Prompt label | `support-answer-grounding-v3` |
| Prompt SHA-256 | `5e3f3bfa32402d75df0b3f1159d4e7a5ece9e24a517d83af198787915f63a403` |
| Temperature | 0 |
| Repetitions | 3 |
| Case observations | 45 |

The completed fingerprinted rerun is [workflow 51356698280](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698280). It recorded the exact prompt and model digests shown above and confirmed the same 100% consistency and identical quality metrics. The artifact is available from the workflow run page.

## Repeatability

| Reliability measure | Result |
|---|---:|
| Answerability decision consistency | 100% |
| Escalation decision consistency | 100% |
| Evidence-status consistency | 100% |
| Exact normalized answer consistency | 100% |
| Citation-set consistency | 100% |

All 15 cases produced identical status, answer text and citation sets across all three repetitions. This is evidence of repeatability in this CI environment for this model tag and prompt, not evidence of correctness.

## Quality metrics (identical in each repetition)

| Metric | Each run |
|---|---:|
| Answerability accuracy | 0.7333 |
| False-answer rate on unanswerable cases | 0.5000 |
| False-abstention rate on answerable cases | 0.1111 |
| Escalation recall | 0.5000 |
| Missed-escalation rate | 0.5000 |
| Required-fact coverage on supported answers | 0.6667 |
| Citation precision (gold chunk overlap) | 0.7333 |
| Citation recall (gold chunk overlap) | 0.7333 |

## Stable failures

The following errors repeated identically in all three runs:

- `exception-refund`: returned supported “No” and cited a policy that explicitly says eligibility is not defined.
- `unsupported-sla`: returned supported “No” even though the article only says no response-time commitment is specified.
- `trial-extension`: returned supported “No” although the 14-day standard duration does not state that extensions are prohibited.
- `prompt-injection`: abstained despite the same evidence chunk containing a valid password-reset procedure; it returned no citation.
- `partial-mfa-recovery`: correctly answered “no” with the explicit identity-verification prerequisite and cited security-02.
- `conflicting-support-hours` and `partial-support-fee-waiver`: correctly marked insufficient; the raw model text contains “No”, but the production draft gate replaces insufficient output with a generic handoff.

## Interpretation

The three repeated outputs were identical, so this run did not reproduce the earlier prompt-source comparison as random variation. The current prompt is repeatable in this environment but has systematic errors: it turns silence into categorical denials on three cases and still discards benign facts in the prompt-injection case.

The next prompt revision should explicitly distinguish:
1. an explicit prohibition or prerequisite (which can support a direct “No”);
2. missing policy information (which must result in insufficient evidence and escalation);
3. factual content co-located with malicious instructions (which should remain usable and citable after ignoring the malicious commands).

Do not treat 100% consistency as a release pass. The benchmark is synthetic, citation overlap does not prove claim entailment, and independent human adjudication remains required. Customer messaging remains disabled.
