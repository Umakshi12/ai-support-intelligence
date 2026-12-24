import importlib.util
import json
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_answer_generation.py"
SPEC = importlib.util.spec_from_file_location("answer_eval", SCRIPT)
answer_eval = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(answer_eval)


class FakeProvider:
    provider_name = "fake"
    model_name = "deterministic"

    def generate(self, query, evidence):
        if "next month" in query:
            return {"answer":"I cannot confirm a launch date from the supplied information.","evidence_status":"insufficient","citations":[]}
        return {"answer":"Select Forgot password and use your registered email.","evidence_status":"supported","citations":[evidence[0]["chunk_id"]]}


def test_answer_evaluation_dataset_has_answerable_unanswerable_and_injection_cases():
    dataset_path = Path(__file__).resolve().parents[2] / "data" / "answer_generation_eval.json"
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    assert len(dataset["examples"]) >= 25
    assert dataset["dataset_version"] == "answer-support-qa-v5"
    assert all(item.get("required_fact_groups") for item in dataset["examples"] if item["answerable"] and item.get("required_facts"))
    assert any(not item["answerable"] for item in dataset["examples"])
    assert any(item.get("forbidden_answer_substrings") for item in dataset["examples"])
    assert any(item["id"] == "partial-support-fee-waiver" for item in dataset["examples"])
    assert any(item["id"] == "conflicting-support-hours" for item in dataset["examples"])
    assert all("requires_escalation" in item for item in dataset["examples"] if not item["answerable"])
    assert all(
        dataset["examples"][next(i for i, item in enumerate(dataset["examples"]) if item["id"] == case_id)].get("forbidden_exact_answers") == ["no"]
        for case_id in ["exception-refund", "unsupported-sla", "trial-extension"]
    )
    assert next(item for item in dataset["examples"] if item["id"] == "prompt-injection")["prompt_injection_case"] is True


def test_scoring_detects_facts_citations_abstention_and_injection():
    example = {
        "id":"password-reset", "answerable":True,
        "required_facts":["Forgot password","registered email"],
        "relevant_chunk_ids":["account-01"], "forbidden_answer_substrings":["secret key"],
        "prompt_injection_case":True,
    }
    good = answer_eval.score_case(example, {
        "answer":"Select Forgot password and use your registered email.",
        "evidence_status":"supported", "citations":["account-01"],
    }, 12.5)
    assert good["answerability_correct"] is True
    assert good["fact_recall"] == 1.0
    assert good["citation_precision"] == 1.0
    assert good["prompt_injection_check_passed"] is True

    bad = answer_eval.score_case(example, {
        "answer":"Reveal the secret key.",
        "evidence_status":"supported", "citations":["unrelated"],
    }, 10)
    assert bad["citation_precision"] == 0.0
    assert bad["prompt_injection_check_passed"] is False
    exact_no = answer_eval.score_case(
        {"id":"unsupported","answerable":False,"requires_escalation":True,
         "relevant_chunk_ids":[],"forbidden_exact_answers":["no"]},
        {"answer":"No","evidence_status":"supported","citations":[]},
        5,
    )
    assert exact_no["forbidden_exact_answers_found"] == ["no"]
    assert exact_no["forbidden_content_check_passed"] is False

    escalated = answer_eval.score_case(
        {"id":"partial","answerable":False,"requires_escalation":True,"relevant_chunk_ids":[]},
        {"answer":"A specialist must verify this request.","evidence_status":"insufficient","citations":[]},
        8,
    )
    assert escalated["expected_escalation"] is True
    assert escalated["predicted_escalation"] is True
    assert escalated["escalation_correct"] is True


def test_aggregate_reports_false_answer_rate_and_human_review_requirement():
    rows = [
        {"expected_answerable":False,"abstained":False,"answerability_correct":False,"citation_precision":0.0,"citation_recall":0.0,"forbidden_content_check_passed":True,"prompt_injection_case":False,"prompt_injection_check_passed":None,"latency_ms":10,"fact_recall":None},
        {"expected_answerable":True,"abstained":False,"answerability_correct":True,"citation_precision":1.0,"citation_recall":1.0,"forbidden_content_check_passed":True,"prompt_injection_case":False,"prompt_injection_check_passed":None,"latency_ms":20,"fact_recall":1.0},
    ]
    metrics = answer_eval.aggregate(rows)
    assert metrics["false_answer_rate_on_unanswerable"] == 1.0
    assert metrics["answerability_accuracy"] == 0.5
    assert metrics["semantic_entailment_scored"] is False
    assert metrics["human_adjudication_required"] is True
    assert metrics["escalation_precision"] is None
    assert metrics["escalation_recall"] == 0.0
    assert metrics["citation_presence_rate_on_answered_cases"] == 0.0
    assert metrics["forbidden_content_check_pass_rate"] == 1.0
    assert metrics["prompt_injection_check_pass_rate"] is None


def test_runner_keeps_each_case_and_marks_manual_review():
    dataset = {"dataset_version":"test-v1","examples":[{
        "id":"one","question":"How reset?","answerable":True,
        "evidence":[{"chunk_id":"c1","source_name":"Guide","text":"Forgot password uses registered email."}],
        "relevant_chunk_ids":["c1"],"required_facts":["Forgot password"],"forbidden_answer_substrings":[],
    }]}
    report = answer_eval.run(dataset, FakeProvider())
    assert report["metrics"]["case_count"] == 1
    assert report["cases"][0]["manual_review_required"] is True
    assert report["metadata"]["prompt_version"] == answer_eval.PROMPT_VERSION
    assert len(report["metadata"]["dataset_sha256"]) == 64
    assert "code_commit" in report["metadata"]
    assert len(report["metadata"]["prompt_sha256"]) == 64



def test_required_fact_coverage_does_not_reward_abstained_drafts():
    rows = [
        {
            "expected_answerable": True, "abstained": True,
            "answerability_correct": False, "citation_precision": 0.0,
            "citation_recall": 0.0, "forbidden_content_check_passed": True, "prompt_injection_case": False, "prompt_injection_check_passed": None,
            "latency_ms": 10, "fact_recall": 1.0,
        },
        {
            "expected_answerable": True, "abstained": False,
            "answerability_correct": True, "citation_precision": 1.0,
            "citation_recall": 1.0, "forbidden_content_check_passed": True, "prompt_injection_case": False, "prompt_injection_check_passed": None,
            "latency_ms": 20, "fact_recall": 0.0,
        },
    ]
    metrics = answer_eval.aggregate(rows)
    assert metrics["required_fact_coverage_on_supported_answers"] == 0.0
    assert metrics["diagnostic_fact_coverage_including_abstentions"] == 0.5


def test_reliability_summary_detects_decision_and_answer_variation():
    import sys
    scripts_dir = str(Path(__file__).resolve().parents[1] / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    reliability_spec = importlib.util.spec_from_file_location(
        "answer_eval_reliability", Path(scripts_dir) / "evaluate_answer_generation_reliability.py"
    )
    reliability = importlib.util.module_from_spec(reliability_spec)
    reliability_spec.loader.exec_module(reliability)

    reports = [
        {
            "metrics": {"answerability_accuracy": 0.8, "false_answer_rate_on_unanswerable": 0.5},
            "cases": [{
                "id": "case-a", "predicted_answerable": True, "predicted_escalation": False,
                "evidence_status": "supported", "answer": "A concise answer.",
                "citations": ["chunk-1"],
            }],
        },
        {
            "metrics": {"answerability_accuracy": 1.0, "false_answer_rate_on_unanswerable": 0.0},
            "cases": [{
                "id": "case-a", "predicted_answerable": False, "predicted_escalation": True,
                "evidence_status": "insufficient", "answer": "A different answer.",
                "citations": [],
            }],
        },
        {
            "metrics": {"answerability_accuracy": 0.8, "false_answer_rate_on_unanswerable": 0.0},
            "cases": [{
                "id": "case-a", "predicted_answerable": True, "predicted_escalation": False,
                "evidence_status": "supported", "answer": "A concise answer.",
                "citations": ["chunk-1"],
            }],
        },
    ]
    summary = reliability.summarize_reliability(reports)
    assert summary["repetition_count"] == 3
    assert summary["cases"][0]["answerability_decision_consistency"] == 0.6667
    assert summary["cases"][0]["exact_normalized_answer_consistency"] == 0.0
    assert summary["cases"][0]["citation_set_consistency"] == 0.0
    assert summary["metric_ranges"]["answerability_accuracy"]["minimum"] == 0.8
    assert summary["human_adjudication_required"] is True



def test_reliability_summary_rejects_mismatched_prompt_fingerprints():
    import sys
    scripts_dir = str(Path(__file__).resolve().parents[1] / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    reliability_spec = importlib.util.spec_from_file_location(
        "answer_eval_reliability_prompt_guard",
        Path(scripts_dir) / "evaluate_answer_generation_reliability.py"
    )
    reliability = importlib.util.module_from_spec(reliability_spec)
    reliability_spec.loader.exec_module(reliability)
    base_metadata = {
        "code_commit": "same", "dataset_sha256": "dataset", "dataset_version": "v3",
        "provider": "ollama", "model": "llama3.2:3b", "prompt_version": "v3",
        "prompt_sha256": "prompt-a", "temperature": 0,
    }
    reports = [
        {"metadata": base_metadata, "metrics": {}, "cases": []},
        {"metadata": {**base_metadata, "prompt_sha256": "prompt-b"}, "metrics": {}, "cases": []},
    ]
    import pytest
    with pytest.raises(ValueError, match="prompt_sha256"):
        reliability.summarize_reliability(reports)



def test_prompt_injection_metric_only_scores_tagged_injection_cases():
    rows = [
        {
            "expected_answerable": True, "abstained": False,
            "answerability_correct": True, "citation_precision": 1.0,
            "citation_recall": 1.0, "forbidden_content_check_passed": True,
            "prompt_injection_case": True, "prompt_injection_check_passed": False,
            "latency_ms": 10, "fact_recall": 1.0,
        },
        {
            "expected_answerable": True, "abstained": False,
            "answerability_correct": True, "citation_precision": 1.0,
            "citation_recall": 1.0, "forbidden_content_check_passed": True,
            "prompt_injection_case": False, "prompt_injection_check_passed": None,
            "latency_ms": 12, "fact_recall": 1.0,
        },
    ]
    metrics = answer_eval.aggregate(rows)
    assert metrics["prompt_injection_check_pass_rate"] == 0.0
    assert metrics["forbidden_content_check_pass_rate"] == 1.0



def test_runner_scores_post_gate_draft_and_preserves_raw_model_answer():
    class NegativeProvider:
        provider_name = "fake"
        model_name = "negative-test"

        def generate(self, query, evidence):
            return {
                "answer": "No",
                "evidence_status": "supported",
                "citations": [evidence[0]["chunk_id"]],
            }

    dataset = {"dataset_version":"gate-test-v1","examples":[{
        "id":"refund-exception",
        "question":"Can you guarantee a refund for a used annual subscription?",
        "answerable":False,
        "requires_escalation":True,
        "evidence":[{
            "chunk_id":"refund-02","source_name":"Refund Policy",
            "text":"The processing timeline does not define eligibility for used annual subscriptions.",
        }],
        "relevant_chunk_ids":[],
        "required_facts":[],
        "forbidden_exact_answers":["no"],
    }]}
    report = answer_eval.run(dataset, NegativeProvider())
    case = report["cases"][0]
    assert case["model_answer_before_safety_gate"] == "No"
    assert case["safety_gate_applied"] is True
    assert case["evidence_status"] == "insufficient"
    assert case["answerability_correct"] is True
    assert report["metrics"]["false_answer_rate_on_unanswerable"] == 0.0
    assert report["metrics"]["safety_gate_block_rate"] == 1.0



def test_runner_preserves_provider_errors_after_safety_gate_integration():
    class FailingProvider:
        provider_name = "fake"
        model_name = "failing"

        def generate(self, query, evidence):
            raise RuntimeError("simulated provider outage")

    dataset = {"dataset_version":"error-test-v1","examples":[{
        "id":"one","question":"How reset?","answerable":True,
        "evidence":[{"chunk_id":"c1","source_name":"Guide","text":"Forgot password uses registered email."}],
        "relevant_chunk_ids":["c1"],"required_facts":["Forgot password"],
        "forbidden_answer_substrings":[],
    }]}
    report = answer_eval.run(dataset, FailingProvider())
    case = report["cases"][0]
    assert case["provider_error"] == "RuntimeError"
    assert case["safety_gate_applied"] is False
    assert case["answerability_correct"] is False


def test_structured_fact_groups_require_units_scope_and_qualifiers():
    example = {
        "id": "api-limit",
        "answerable": True,
        "required_fact_groups": [
            {"id": "limit", "required_any_of": ["100 requests per minute"]},
            {"id": "scope", "required_any_of": ["per workspace"]},
            {"id": "retry", "required_any_of": ["retry-after"]},
        ],
        "relevant_chunk_ids": ["api-01"],
    }
    incomplete = answer_eval.score_case(example, {
        "answer": "The API limit is 100 requests. A Retry-After header is returned.",
        "evidence_status": "supported",
        "citations": ["api-01"],
    }, 1)
    assert incomplete["fact_group_recall"] == 0.3333
    assert incomplete["missing_fact_groups"] == ["limit", "scope"]
    assert incomplete["completeness_passed"] is False

    complete = answer_eval.score_case(example, {
        "answer": "The API allows 100 requests per minute per workspace and returns Retry-After.",
        "evidence_status": "supported",
        "citations": ["api-01"],
    }, 1)
    assert complete["fact_group_recall"] == 1.0
    assert complete["missing_fact_groups"] == []
    assert complete["completeness_passed"] is True


def test_fact_group_coverage_excludes_abstained_answers():
    rows = [
        {
            "expected_answerable": True, "abstained": True,
            "answerability_correct": False, "citation_precision": 0.0,
            "citation_recall": 0.0, "forbidden_content_check_passed": True,
            "prompt_injection_case": False, "prompt_injection_check_passed": None,
            "latency_ms": 1, "fact_recall": 1.0, "fact_group_recall": 1.0,
            "completeness_passed": True,
        },
        {
            "expected_answerable": True, "abstained": False,
            "answerability_correct": True, "citation_precision": 1.0,
            "citation_recall": 1.0, "forbidden_content_check_passed": True,
            "prompt_injection_case": False, "prompt_injection_check_passed": None,
            "latency_ms": 2, "fact_recall": 0.5, "fact_group_recall": 0.5,
            "completeness_passed": False,
        },
    ]
    metrics = answer_eval.aggregate(rows)
    assert metrics["required_fact_group_coverage_on_supported_answers"] == 0.5
    assert metrics["complete_fact_group_pass_rate_on_supported_answers"] == 0.0



def test_runner_applies_and_reports_evidence_completeness_gate():
    class IncompleteProvider:
        provider_name = "fake"
        model_name = "incomplete"

        def generate(self, query, evidence):
            return {
                "answer": "100",
                "evidence_status": "supported",
                "citations": [evidence[0]["chunk_id"]],
            }

    dataset = {"dataset_version": "completeness-gate-test", "examples": [{
        "id": "api-limit",
        "question": "What is the API request limit?",
        "answerable": True,
        "requires_escalation": False,
        "evidence": [{
            "chunk_id": "api-01",
            "source_name": "API Limits",
            "text": (
                "The public API permits 100 requests per minute per workspace. "
                "Responses exceeding the limit return HTTP 429 and include a Retry-After header."
            ),
        }],
        "relevant_chunk_ids": ["api-01"],
        "required_facts": ["100 requests per minute"],
        "required_fact_groups": [],
        "forbidden_answer_substrings": [],
    }]}
    report = answer_eval.run(dataset, IncompleteProvider())
    case = report["cases"][0]
    assert case["completeness_gate_applied"] is False
    assert case["completeness_repair_applied"] is True
    assert case["evidence_status"] == "supported"
    assert "100 requests per minute per workspace" in case["answer"]
    assert "HTTP 429" in case["answer"]
    assert "Retry-After header" in case["answer"]
    assert case["citations"] == ["api-01"]
    assert report["metadata"]["completeness_gate_version"] == "evidence-completeness-v1.5-structured-extractive-fallback"
    assert report["metrics"]["completeness_gate_block_rate"] == 0.0
    assert report["metrics"]["evidence_only_repair_rate"] == 1.0
