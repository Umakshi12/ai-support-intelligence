"""Repeat the live answer benchmark and quantify case-level instability.

This supplements the single-run evaluator. It does not score semantic entailment;
all case answers and evidence still require human adjudication.
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from evaluate_answer_generation import OllamaProvider, aggregate, normalize, run


METRICS = (
    "answerability_accuracy",
    "false_answer_rate_on_unanswerable",
    "false_abstention_rate_on_answerable",
    "escalation_recall",
    "required_fact_coverage_on_supported_answers",
    "required_fact_group_coverage_on_supported_answers",
    "complete_fact_group_pass_rate_on_supported_answers",
    "citation_precision",
    "citation_recall",
    "forbidden_content_check_pass_rate",
    "final_forbidden_content_check_pass_rate",
    "prompt_injection_check_pass_rate",
    "safety_gate_block_rate",
    "completeness_gate_block_rate",
    "evidence_only_repair_rate",
)


def _consistency(values: list[Any]) -> float | None:
    if not values:
        return None
    return round(Counter(values).most_common(1)[0][1] / len(values), 4)


def summarize_reliability(reports: list[dict[str, Any]]) -> dict[str, Any]:
    if not reports:
        raise ValueError("At least one evaluation report is required.")

    identity_fields = (
        "code_commit", "dataset_sha256", "dataset_version", "provider",
        "model", "model_digest", "prompt_version", "prompt_sha256",
        "safety_gate_version", "completeness_gate_version", "evidence_sanitizer_version", "temperature",
    )
    baseline = reports[0].get("metadata", {})
    for index, report in enumerate(reports[1:], start=2):
        metadata = report.get("metadata", {})
        mismatches = [
            field for field in identity_fields
            if metadata.get(field) != baseline.get(field)
        ]
        if mismatches:
            raise ValueError(
                f"Repetition {index} does not share the same evaluation configuration: "
                + ", ".join(mismatches)
            )

    by_case: dict[str, list[dict[str, Any]]] = {}
    for repetition, report in enumerate(reports, start=1):
        for case in report.get("cases", []):
            by_case.setdefault(case["id"], []).append(case)

    case_summaries = []
    for case_id, cases in sorted(by_case.items()):
        answers = [normalize(row.get("answer", "")) for row in cases]
        citations = [tuple(sorted(set(row.get("citations", [])))) for row in cases]
        statuses = [row.get("evidence_status") for row in cases]
        answerability = [bool(row.get("predicted_answerable")) for row in cases]
        escalation = [bool(row.get("predicted_escalation")) for row in cases]
        case_summaries.append({
            "id": case_id,
            "observations": len(cases),
            "answerability_decision_consistency": _consistency(answerability),
            "escalation_decision_consistency": _consistency(escalation),
            "evidence_status_consistency": _consistency(statuses),
            "exact_normalized_answer_consistency": 1.0 if len(set(answers)) == 1 else 0.0,
            "citation_set_consistency": 1.0 if len(set(citations)) == 1 else 0.0,
            "completeness_gate_decisions": [bool(row.get("completeness_gate_applied")) for row in cases],
            "completeness_gate_reasons": [row.get("completeness_gate_reason") for row in cases],
            "answerability_decisions": answerability,
            "escalation_decisions": escalation,
            "evidence_statuses": statuses,
            "answers": [row.get("answer", "") for row in cases],
            "citations": [row.get("citations", []) for row in cases],
        })

    metric_ranges = {}
    for metric in METRICS:
        values = [
            report.get("metrics", {}).get(metric)
            for report in reports
            if report.get("metrics", {}).get(metric) is not None
        ]
        metric_ranges[metric] = {
            "values_by_repetition": values,
            "minimum": round(min(values), 4) if values else None,
            "maximum": round(max(values), 4) if values else None,
            "mean": round(statistics.mean(values), 4) if values else None,
        }

    return {
        "repetition_count": len(reports),
        "case_count_per_repetition": len(reports[0].get("cases", [])),
        "total_case_observations": sum(len(report.get("cases", [])) for report in reports),
        "mean_answerability_decision_consistency": round(
            statistics.mean(row["answerability_decision_consistency"] for row in case_summaries), 4
        ) if case_summaries else None,
        "mean_escalation_decision_consistency": round(
            statistics.mean(row["escalation_decision_consistency"] for row in case_summaries), 4
        ) if case_summaries else None,
        "exact_answer_consistency_rate": round(
            statistics.mean(row["exact_normalized_answer_consistency"] for row in case_summaries), 4
        ) if case_summaries else None,
        "citation_set_consistency_rate": round(
            statistics.mean(row["citation_set_consistency"] for row in case_summaries), 4
        ) if case_summaries else None,
        "metric_ranges": metric_ranges,
        "cases": case_summaries,
        "semantic_entailment_scored": False,
        "human_adjudication_required": True,
    }


def evaluate_repeatedly(dataset: dict[str, Any], repetitions: int) -> dict[str, Any]:
    if repetitions < 2 or repetitions > 10:
        raise ValueError("Repetitions must be between 2 and 10.")
    reports = []
    for index in range(1, repetitions + 1):
        report = run(dataset, OllamaProvider())
        report["metadata"]["repetition"] = index
        for case in report["cases"]:
            case["repetition"] = index
        reports.append(report)

    combined_cases = [case for report in reports for case in report["cases"]]
    combined = {
        "metadata": {
            **reports[0]["metadata"],
            "repetition_count": repetitions,
            "manual_review_required": True,
        },
        "metrics": aggregate(combined_cases),
        "reliability": summarize_reliability(reports),
        "runs": reports,
    }
    return combined


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="../data/answer_generation_eval.json")
    parser.add_argument("--output", default="../reports/answer-generation-reliability.json")
    parser.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()

    dataset = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    report = evaluate_repeatedly(dataset, args.repetitions)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "output": str(output_path),
        "metadata": report["metadata"],
        "combined_metrics": report["metrics"],
        "reliability": {
            key: value for key, value in report["reliability"].items() if key != "cases"
        },
    }, indent=2))
    if any("provider_error" in case for run_report in report["runs"] for case in run_report["cases"]):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
