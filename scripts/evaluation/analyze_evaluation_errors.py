#!/usr/bin/env python3
"""Create deterministic, record-level error analysis from a DiscoveryGapBench report.

This consumes an existing evaluation report only; it does not generate predictions,
change scores, or infer missing gold labels.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

METRICS = (
    "gap_status_accuracy", "evidence_precision", "evidence_recall",
    "evidence_f1", "evidence_stance_accuracy", "rating_mae",
)


def analyze_report(report: Any, system_id: str | None = None) -> dict[str, Any]:
    if not isinstance(report, dict):
        raise ValueError("evaluation report root must be an object")
    # Comparison artifacts wrap the original evaluator report per system/variant.
    # Select one explicitly so error analysis never mixes different systems.
    if not isinstance(report.get("per_record"), list):
        containers = (("per_system_reports", "system"), ("per_variant_reports", "variant"))
        selected = None
        for container_key, label in containers:
            collection = report.get(container_key)
            if isinstance(collection, dict):
                if system_id is None:
                    raise ValueError(f"{container_key} requires --system to select one {label}")
                selected = collection.get(system_id)
                if selected is None:
                    raise ValueError(f"{label} {system_id!r} not found in {container_key}")
                break
        if selected is None:
            raise ValueError("evaluation report must contain per_record or a supported comparison report")
        report = selected
    benchmark = report.get("benchmark")
    if not isinstance(benchmark, dict):
        raise ValueError("evaluation report must contain benchmark metadata")
    run_metadata = report.get("run_metadata")
    if not isinstance(run_metadata, dict):
        raise ValueError("evaluation report must contain run_metadata")
    rows = report.get("per_record")
    if not isinstance(rows, list) or not rows:
        raise ValueError("evaluation report per_record must be a non-empty array")

    seen: set[str] = set()
    normalized = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"per_record[{index}] must be an object")
        record_id = row.get("record_id")
        metrics = row.get("metrics")
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError(f"per_record[{index}].record_id must be non-empty")
        if record_id in seen:
            raise ValueError(f"duplicate per_record ID: {record_id}")
        seen.add(record_id)
        if not isinstance(metrics, dict):
            raise ValueError(f"per_record[{index}].metrics must be an object")
        clean = {}
        for key in METRICS:
            value = metrics.get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"per_record[{index}].metrics.{key} must be numeric")
            if not 0 <= float(value) <= 1 and key != "rating_mae":
                raise ValueError(f"per_record[{index}].metrics.{key} must be in [0, 1]")
            if key == "rating_mae" and not 0 <= float(value) <= 3:
                raise ValueError(f"per_record[{index}].metrics.rating_mae must be in [0, 3]")
            clean[key] = float(value)
        normalized.append({"record_id": record_id, "metrics": clean})

    normalized.sort(key=lambda row: (
        row["metrics"]["gap_status_accuracy"],
        row["metrics"]["evidence_f1"],
        -row["metrics"]["rating_mae"],
        row["record_id"],
    ))
    means = {
        key: sum(row["metrics"][key] for row in normalized) / len(normalized)
        for key in METRICS
    }
    return {
        "analysis_schema_version": "1.0",
        "run_metadata": run_metadata,
        "benchmark": benchmark,
        "record_count": len(normalized),
        "aggregate_means_recomputed_from_per_record": means,
        "error_counts": {
            "gap_status_misclassifications": sum(
                row["metrics"]["gap_status_accuracy"] == 0 for row in normalized
            ),
            "zero_evidence_f1": sum(row["metrics"]["evidence_f1"] == 0 for row in normalized),
            "zero_evidence_recall": sum(row["metrics"]["evidence_recall"] == 0 for row in normalized),
            "zero_stance_accuracy": sum(row["metrics"]["evidence_stance_accuracy"] == 0 for row in normalized),
            "rating_mae_above_1": sum(row["metrics"]["rating_mae"] > 1 for row in normalized),
        },
        "worst_records": normalized[:min(20, len(normalized))],
        "best_records": list(reversed(normalized[-min(10, len(normalized)):])),
        "interpretation_notes": [
            "Worst-record ordering prioritizes gap-status errors, then evidence F1, then rating MAE.",
            "A zero stance-accuracy score can mean no overlapping evidence; inspect evidence precision and recall together.",
            "This report contains record IDs and metrics only; it does not expose reviewer identities or source text.",
            "Aggregate means are recomputed from per-record values and are descriptive, not causal explanations.",
        ],
    }


def render_markdown(analysis: dict[str, Any]) -> str:
    benchmark = analysis["benchmark"]
    metadata = analysis["run_metadata"]
    lines = [
        "# DiscoveryGapBench Error Analysis", "",
        f"- System: {metadata.get('system_id', 'unknown')}",
        f"- Run: {metadata.get('run_id', 'unknown')}",
        f"- Benchmark: {benchmark.get('benchmark_id', 'unknown')} {benchmark.get('benchmark_version', '')}",
        f"- Split: {benchmark.get('split', 'unknown')}",
        f"- Records: {analysis['record_count']}", "",
        "## Aggregate metrics", "",
        "| Metric | Mean |", "|---|---:|",
    ]
    for key, value in analysis["aggregate_means_recomputed_from_per_record"].items():
        lines.append(f"| {key} | {value:.4f} |")
    lines.extend(["", "## Error counts", ""])
    for key, value in analysis["error_counts"].items():
        lines.append(f"- {key.replace('_', ' ')}: {value}")
    lines.extend(["", "## Highest-priority records", "",
                  "| Record ID | Status accuracy | Evidence F1 | Recall | Stance accuracy | Rating MAE |",
                  "|---|---:|---:|---:|---:|---:|"])
    for row in analysis["worst_records"]:
        m = row["metrics"]
        lines.append(
            f"| {row['record_id']} | {m['gap_status_accuracy']:.3f} | "
            f"{m['evidence_f1']:.3f} | {m['evidence_recall']:.3f} | "
            f"{m['evidence_stance_accuracy']:.3f} | {m['rating_mae']:.3f} |"
        )
    lines.extend(["", "## Interpretation notes", ""])
    lines.extend(f"- {note}" for note in analysis["interpretation_notes"])
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--system", help="System ID or ablation variant when input is a comparison artifact")
    parser.add_argument("--json-output", required=True, type=Path)
    parser.add_argument("--markdown-output", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        analysis = analyze_report(report, system_id=args.system)
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps(analysis, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        args.markdown_output.write_text(render_markdown(analysis), encoding="utf-8")
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 1
    print(json.dumps({"ok": True, "record_count": analysis["record_count"],
                      "json_output": str(args.json_output),
                      "markdown_output": str(args.markdown_output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
