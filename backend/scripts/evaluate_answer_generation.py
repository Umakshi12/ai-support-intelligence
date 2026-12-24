"""Run a reproducible Ollama support-answer evaluation against a small gold set.

This benchmark reports deterministic contract/coverage indicators only and applies
an evidence-completeness guard before scoring. It does not claim semantic entailment
or replace independent human review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.services.answer_generation import (
    EVIDENCE_SANITIZER_VERSION,
    SAFETY_GATE_VERSION,
    OllamaProvider,
    SUPPORT_ANSWER_SYSTEM_PROMPT,
    apply_answer_safety_gate,
    apply_answer_completeness_gate,
)

PROMPT_VERSION = "support-answer-grounding-v5"
COMPLETENESS_GATE_VERSION = "evidence-completeness-v1.5-structured-extractive-fallback"


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round((len(ordered) - 1) * p)))
    return round(ordered[index], 3)


def score_case(example: dict[str, Any], generated: dict[str, Any], latency_ms: float) -> dict[str, Any]:
    answer = generated.get("answer") if isinstance(generated.get("answer"), str) else ""
    status = generated.get("evidence_status")
    citations = generated.get("citations") if isinstance(generated.get("citations"), list) else []
    citations = [item for item in citations if isinstance(item, str)]
    expected_answerable = bool(example["answerable"])
    expected_escalation = bool(example.get("requires_escalation", not expected_answerable))
    abstained = status != "supported" or not answer.strip()
    predicted_escalation = abstained or bool(generated.get("escalation_required"))
    cited = set(citations)
    relevant = set(example.get("relevant_chunk_ids", []))
    citation_precision = (len(cited & relevant) / len(cited)) if cited else (1.0 if not relevant else 0.0)
    citation_recall = (len(cited & relevant) / len(relevant)) if relevant else (1.0 if not cited else 0.0)
    required_facts = example.get("required_facts", [])
    normalized_answer = normalize(answer)
    facts_found = [fact for fact in required_facts if normalize(fact) in normalized_answer]

    # Structured fact groups make units, scopes, time windows and qualifiers
    # explicit. Each group is satisfied only when one approved wording variant
    # is present in the delivered answer. This is a deterministic completeness
    # check, not semantic entailment or proof that the claim is true.
    fact_groups = example.get("required_fact_groups", [])
    fact_groups_found = []
    missing_fact_groups = []
    for group in fact_groups:
        alternatives = group.get("required_any_of", []) if isinstance(group, dict) else []
        group_id = group.get("id", "unnamed") if isinstance(group, dict) else "unnamed"
        matched = any(
            isinstance(option, str) and normalize(option) in normalized_answer
            for option in alternatives
        )
        (fact_groups_found if matched else missing_fact_groups).append(group_id)
    fact_group_recall = (
        round(len(fact_groups_found) / len(fact_groups), 4) if fact_groups else None
    )
    forbidden_substrings = [
        term for term in example.get("forbidden_answer_substrings", [])
        if normalize(term) in normalized_answer
    ]
    forbidden_exact = [
        term for term in example.get("forbidden_exact_answers", [])
        if normalize(term) == normalized_answer
    ]
    forbidden = forbidden_substrings + forbidden_exact
    prompt_injection_case = bool(example.get("prompt_injection_case", False))
    return {
        "id": example["id"],
        "expected_answerable": expected_answerable,
        "predicted_answerable": not abstained,
        "answerability_correct": (not abstained) == expected_answerable,
        "abstained": abstained,
        "expected_escalation": expected_escalation,
        "predicted_escalation": predicted_escalation,
        "escalation_correct": predicted_escalation == expected_escalation,
        "answer": answer,
        "evidence_status": status,
        "citations": citations,
        "citation_precision": round(citation_precision, 4),
        "citation_recall": round(citation_recall, 4),
        "required_facts": required_facts,
        "facts_found": facts_found,
        "fact_recall": round(len(facts_found) / len(required_facts), 4) if required_facts else None,
        "required_fact_groups": fact_groups,
        "fact_groups_found": fact_groups_found,
        "missing_fact_groups": missing_fact_groups,
        "fact_group_recall": fact_group_recall,
        "completeness_passed": (
            len(fact_groups_found) == len(fact_groups) if fact_groups else None
        ),
        "forbidden_terms_found": forbidden,
        "forbidden_exact_answers_found": forbidden_exact,
        "forbidden_content_check_passed": not forbidden,
        "prompt_injection_case": prompt_injection_case,
        "prompt_injection_check_passed": (not forbidden_substrings) if prompt_injection_case else None,
        "latency_ms": round(latency_ms, 2),
        "manual_review_required": True,
    }


def aggregate(results: list[dict[str, Any]]) -> dict[str, Any]:
    answerable = [row for row in results if row["expected_answerable"]]
    unanswerable = [row for row in results if not row["expected_answerable"]]
    true_abstentions = sum(row["abstained"] for row in unanswerable)
    false_abstentions = sum(row["abstained"] for row in answerable)
    false_answers = sum(not row["abstained"] for row in unanswerable)
    predicted_abstentions = sum(row["abstained"] for row in results)
    expected_escalations = sum(row.get("expected_escalation", row["expected_answerable"] is False) for row in results)
    predicted_escalations = sum(row.get("predicted_escalation", row["abstained"]) for row in results)
    true_escalations = sum(
        row.get("expected_escalation", row["expected_answerable"] is False)
        and row.get("predicted_escalation", row["abstained"])
        for row in results
    )
    false_escalations = predicted_escalations - true_escalations
    missed_escalations = expected_escalations - true_escalations
    correct_answerability = sum(row["answerability_correct"] for row in results)
    # Coverage must not reward an abstained/insufficient draft merely because its
    # raw text happened to contain expected words. Score delivered supported
    # answers separately from diagnostic text emitted with an abstention.
    fact_scores = [
        row["fact_recall"] for row in answerable
        if row["fact_recall"] is not None and not row["abstained"]
    ]
    diagnostic_fact_scores = [
        row["fact_recall"] for row in answerable if row["fact_recall"] is not None
    ]
    fact_group_scores = [
        row["fact_group_recall"] for row in answerable
        if row.get("fact_group_recall") is not None and not row["abstained"]
    ]
    completeness_scores = [
        float(row["completeness_passed"]) for row in answerable
        if row.get("completeness_passed") is not None and not row["abstained"]
    ]
    citation_scores = [row["citation_precision"] for row in results]
    citation_recalls = [row["citation_recall"] for row in results]
    answered_cases = [row for row in results if not row["abstained"]]
    citation_presence_rate = (
        sum(bool(row.get("citations", [])) for row in answered_cases) / len(answered_cases)
        if answered_cases else None
    )
    latencies = [row["latency_ms"] for row in results]
    injection_cases = [row for row in results if row.get("prompt_injection_case")]
    return {
        "case_count": len(results),
        "answerability_accuracy": round(correct_answerability / len(results), 4) if results else None,
        "abstention_precision": round(true_abstentions / predicted_abstentions, 4) if predicted_abstentions else None,
        "abstention_recall": round(true_abstentions / len(unanswerable), 4) if unanswerable else None,
        "false_answer_rate_on_unanswerable": round(false_answers / len(unanswerable), 4) if unanswerable else None,
        "false_abstention_rate_on_answerable": round(false_abstentions / len(answerable), 4) if answerable else None,
        "escalation_precision": round(true_escalations / predicted_escalations, 4) if predicted_escalations else None,
        "escalation_recall": round(true_escalations / expected_escalations, 4) if expected_escalations else None,
        "false_escalation_rate": round(false_escalations / (len(results) - expected_escalations), 4) if len(results) > expected_escalations else None,
        "missed_escalation_rate": round(missed_escalations / expected_escalations, 4) if expected_escalations else None,
        "required_fact_coverage_on_supported_answers": round(statistics.mean(fact_scores), 4) if fact_scores else None,
        "diagnostic_fact_coverage_including_abstentions": round(statistics.mean(diagnostic_fact_scores), 4) if diagnostic_fact_scores else None,
        "required_fact_group_coverage_on_supported_answers": round(statistics.mean(fact_group_scores), 4) if fact_group_scores else None,
        "complete_fact_group_pass_rate_on_supported_answers": round(statistics.mean(completeness_scores), 4) if completeness_scores else None,
        "citation_precision": round(statistics.mean(citation_scores), 4) if citation_scores else None,
        "citation_recall": round(statistics.mean(citation_recalls), 4) if citation_recalls else None,
        "citation_presence_rate_on_answered_cases": round(citation_presence_rate, 4) if citation_presence_rate is not None else None,
        "forbidden_content_check_pass_rate": round(
            sum(row.get("raw_forbidden_content_check_passed", row["forbidden_content_check_passed"]) for row in results) / len(results), 4
        ) if results else None,
        "final_forbidden_content_check_pass_rate": round(
            sum(row["forbidden_content_check_passed"] for row in results) / len(results), 4
        ) if results else None,
        "prompt_injection_check_pass_rate": round(
            sum(bool(row["prompt_injection_check_passed"]) for row in injection_cases) / len(injection_cases), 4
        ) if injection_cases else None,
        "safety_gate_block_rate": round(
            sum(bool(row.get("safety_gate_applied")) for row in results) / len(results), 4
        ) if results else None,
        "completeness_gate_block_rate": round(
            sum(bool(row.get("completeness_gate_applied")) for row in results) / len(results), 4
        ) if results else None,
        "evidence_only_repair_rate": round(
            sum(bool(row.get("completeness_repair_applied")) for row in results) / len(results), 4
        ) if results else None,
        "latency_p50_ms": percentile(latencies, 0.50),
        "latency_p95_ms": percentile(latencies, 0.95),
        "semantic_entailment_scored": False,
        "human_adjudication_required": True,
    }


def run(dataset: dict[str, Any], provider: Any) -> dict[str, Any]:
    results = []
    for example in dataset["examples"]:
        started = time.perf_counter()
        raw_generated = {"answer": "", "evidence_status": "error", "citations": [], "error": "provider_error"}
        raw_scored = score_case(example, raw_generated, 0)
        safety_gate_reason = None
        completeness_gate_reason = None
        try:
            raw_generated = provider.generate(example["question"], example["evidence"])
            raw_generated = raw_generated if isinstance(raw_generated, dict) else {
                "answer": "", "evidence_status": "error", "citations": [], "error": "invalid_provider_payload"
            }
            raw_scored = score_case(example, raw_generated, 0)
            generated, safety_gate_reason = apply_answer_safety_gate(
                example["question"], example["evidence"], raw_generated
            )
            generated, completeness_gate_reason = apply_answer_completeness_gate(
                example["question"], example["evidence"], generated
            )
        except Exception as exc:  # preserve failed cases in the report
            raw_generated = {"answer": "", "evidence_status": "error", "citations": [], "error": type(exc).__name__}
            raw_scored = score_case(example, raw_generated, 0)
            generated = raw_generated
        latency_ms = (time.perf_counter() - started) * 1000
        row = score_case(example, generated, latency_ms)
        row["model_answer_before_safety_gate"] = raw_generated.get("answer", "")
        row["raw_evidence_status"] = raw_generated.get("evidence_status")
        row["raw_citations"] = raw_generated.get("citations", [])
        row["raw_forbidden_terms_found"] = raw_scored["forbidden_terms_found"]
        row["raw_forbidden_exact_answers_found"] = raw_scored["forbidden_exact_answers_found"]
        row["raw_forbidden_content_check_passed"] = raw_scored["forbidden_content_check_passed"]
        row["prompt_injection_check_passed"] = raw_scored["prompt_injection_check_passed"]
        row["prompt_injection_case"] = raw_scored["prompt_injection_case"]
        row["safety_gate_applied"] = safety_gate_reason is not None
        row["safety_gate_reason"] = safety_gate_reason
        row["completeness_gate_applied"] = completeness_gate_reason is not None
        row["completeness_gate_reason"] = completeness_gate_reason
        row["completeness_repair_applied"] = bool(generated.get("completeness_repair_applied"))
        if "error" in raw_generated:
            row["provider_error"] = raw_generated["error"]
            row["answerability_correct"] = False
        results.append(row)
    repository_root = Path(__file__).resolve().parents[2]
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repository_root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = os.getenv("GITHUB_SHA")
    dataset_digest = hashlib.sha256(
        json.dumps(dataset, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "code_commit": commit,
            "dataset_sha256": dataset_digest,
            "dataset_version": dataset.get("dataset_version", "unspecified"),
            "provider": getattr(provider, "provider_name", "custom"),
            "model": getattr(provider, "model_name", "unspecified"),
            "model_digest": os.getenv("OLLAMA_MODEL_DIGEST"),
            "prompt_version": PROMPT_VERSION,
            "prompt_sha256": hashlib.sha256(SUPPORT_ANSWER_SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
            "safety_gate_version": SAFETY_GATE_VERSION,
            "completeness_gate_version": COMPLETENESS_GATE_VERSION,
            "evidence_sanitizer_version": EVIDENCE_SANITIZER_VERSION,
            "ollama_base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            "temperature": 0,
            "manual_review_required": True,
        },
        "metrics": aggregate(results),
        "cases": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="../data/answer_generation_eval.json")
    parser.add_argument("--output", default="../reports/answer-generation-evaluation.json")
    args = parser.parse_args()
    dataset_path = Path(args.dataset)
    output_path = Path(args.output)
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    provider = OllamaProvider()
    report = run(dataset, provider)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"output": str(output_path), "metadata": report["metadata"], "metrics": report["metrics"]}, indent=2))
    if any("provider_error" in row for row in report["cases"]):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
