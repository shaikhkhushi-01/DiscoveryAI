import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "evaluation"))

from assemble_evaluation_dossier import assemble, render_markdown  # noqa: E402


def _baseline():
    return {"protocol": {"benchmark_id": "dgb", "benchmark_version": "1",
        "annotation_rubric_version": "r1", "corpus_ids": ["c1"], "split": "test", "record_count": 2},
        "systems": {"llm_only": {}, "vector_rag": {}, "graph_rag": {},
                    "hybrid_retrieval": {}, "discoveryai_full": {}}}


def _ablation():
    return {"protocol": {"benchmark_id": "dgb", "benchmark_version": "1",
        "annotation_rubric_version": "r1", "corpus_ids": ["c1"], "split": "test", "record_count": 2},
        "variants": {"full": {}, "without_vector_retrieval": {},
                     "without_graph_retrieval": {}, "without_research_critic": {},
                     "without_temporal_signals": {}, "without_discovery_score": {}}}


def test_dossier_marks_missing_artifacts_pending_not_zero():
    result = assemble(baseline=_baseline(), ablation=None, error_analysis=None, manifests=[])
    assert result["overall_status"] == "partial_evidence"
    assert result["sections"]["six_configuration_ablations"] == "pending_artifact"
    assert result["sections"]["record_level_error_analysis"] == "pending_artifact"
    assert result["baseline_comparison"] is not None
    assert "Pending" in render_markdown(result)


def test_dossier_rejects_mismatched_comparison_protocols():
    ablation = _ablation()
    ablation["protocol"]["corpus_ids"] = ["other-corpus"]
    with pytest.raises(ValueError, match="do not share"):
        assemble(baseline=_baseline(), ablation=ablation, error_analysis=None, manifests=[])


def test_dossier_rejects_duplicate_manifests():
    manifest = {"run_id": "run-1", "system_id": "full"}
    with pytest.raises(ValueError, match="duplicate run manifest"):
        assemble(baseline=None, ablation=None, error_analysis=None,
                 manifests=[manifest, manifest])


def test_dossier_rejects_error_analysis_record_count_mismatch():
    errors = {"record_count": 3, "error_counts": {}}
    with pytest.raises(ValueError, match="record_count does not match"):
        assemble(baseline=_baseline(), ablation=None, error_analysis=errors, manifests=[])


def test_dossier_accepts_matching_comparisons_and_renders_scope():
    result = assemble(baseline=_baseline(), ablation=_ablation(), error_analysis=None, manifests=[])
    assert result["overall_status"] == "partial_evidence"
    md = render_markdown(result)
    assert "Benchmark: dgb" in md
    assert "Corpus IDs: c1" in md


def test_dossier_rejects_manifest_with_mismatched_protocol():
    manifest = {
        "run_id": "run-1",
        "system_id": "full",
        "benchmark": {
            "benchmark_id": "dgb",
            "benchmark_version": "1",
            "annotation_rubric_version": "r1",
            "corpus_ids": ["other-corpus"],
            "split": "test",
            "evaluated_record_count": 2,
        },
    }
    with pytest.raises(ValueError, match="does not match comparison protocol"):
        assemble(baseline=_baseline(), ablation=None, error_analysis=None, manifests=[manifest])


def test_dossier_accepts_manifest_matching_protocol():
    manifest = {
        "run_id": "run-1",
        "system_id": "full",
        "benchmark": {
            "benchmark_id": "dgb",
            "benchmark_version": "1",
            "annotation_rubric_version": "r1",
            "corpus_ids": ["c1"],
            "split": "test",
            "evaluated_record_count": 2,
        },
    }
    result = assemble(baseline=_baseline(), ablation=None, error_analysis=None, manifests=[manifest])
    assert result["sections"]["run_provenance_manifests"] == "included"
