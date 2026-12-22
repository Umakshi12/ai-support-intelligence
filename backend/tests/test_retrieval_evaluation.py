from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from evaluate_retrieval import metrics


def test_metrics_support_multiple_relevant_documents():
    result = metrics(["a", "x", "b", "c"], ["a", "b"], 3)
    assert result["precision_at_k"] == 2 / 3
    assert result["recall_at_k"] == 1.0
    assert result["mrr_at_k"] == 1.0
    assert result["hit_rate_at_k"] == 1.0


def test_metrics_report_zero_recall_for_unanswerable_case():
    result = metrics(["a", "b", "c"], [], 3)
    assert result["precision_at_k"] == 0.0
    assert result["recall_at_k"] == 0.0
    assert result["mrr_at_k"] == 0.0
    assert result["hit_rate_at_k"] == 0.0


def test_metrics_report_miss_when_relevant_document_is_below_k():
    result = metrics(["x", "y", "a"], ["a"], 2)
    assert result["precision_at_k"] == 0.0
    assert result["recall_at_k"] == 0.0
    assert result["mrr_at_k"] == 0.0
    assert result["hit_rate_at_k"] == 0.0
