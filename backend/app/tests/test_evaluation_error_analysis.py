import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPOSITORY_ROOT / "scripts" / "evaluation"))

from analyze_evaluation_errors import analyze_report, render_markdown  # noqa: E402


def _report():
    return {
        "run_metadata": {"run_id": "run-1", "system_id": "hybrid_retrieval"},
        "benchmark": {"benchmark_id": "dgb", "benchmark_version": "0.1", "split": "test"},
        "per_record": [
            {"record_id": "r1", "metrics": {
                "gap_status_accuracy": 0, "evidence_precision": 0.5,
                "evidence_recall": 0, "evidence_f1": 0,
                "evidence_stance_accuracy": 0, "rating_mae": 1.5,
            }},
            {"record_id": "r2", "metrics": {
                "gap_status_accuracy": 1, "evidence_precision": 1,
                "evidence_recall": 1, "evidence_f1": 1,
                "evidence_stance_accuracy": 1, "rating_mae": 0.5,
            }},
        ],
    }


def test_error_analysis_is_deterministic_and_recomputes_aggregates():
    first = analyze_report(_report())
    second = analyze_report(_report())
    assert first == second
    assert first["record_count"] == 2
    assert first["aggregate_means_recomputed_from_per_record"]["evidence_f1"] == 0.5
    assert first["error_counts"]["gap_status_misclassifications"] == 1
    assert first["worst_records"][0]["record_id"] == "r1"
    assert "Highest-priority records" in render_markdown(first)


def test_error_analysis_rejects_duplicate_record_ids():
    report = _report()
    report["per_record"][1]["record_id"] = "r1"
    with pytest.raises(ValueError, match="duplicate per_record ID"):
        analyze_report(report)


def test_error_analysis_rejects_out_of_range_metrics():
    report = _report()
    report["per_record"][0]["metrics"]["evidence_f1"] = 1.5
    with pytest.raises(ValueError, match="must be in"):
        analyze_report(report)


def test_error_analysis_rejects_missing_metric():
    report = _report()
    del report["per_record"][0]["metrics"]["rating_mae"]
    with pytest.raises(ValueError, match="rating_mae must be numeric"):
        analyze_report(report)


def test_error_analysis_selects_full_system_from_baseline_comparison():
    comparison = {"per_system_reports": {"discoveryai_full": _report()}}
    result = analyze_report(comparison, system_id="discoveryai_full")
    assert result["run_metadata"]["system_id"] == "hybrid_retrieval"


def test_error_analysis_requires_selection_for_comparison_report():
    with pytest.raises(ValueError, match="requires --system"):
        analyze_report({"per_system_reports": {"discoveryai_full": _report()}})


def test_error_analysis_rejects_unknown_comparison_system():
    with pytest.raises(ValueError, match="not found"):
        analyze_report({"per_system_reports": {"discoveryai_full": _report()}}, system_id="unknown")
