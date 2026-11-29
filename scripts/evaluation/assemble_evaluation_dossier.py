#!/usr/bin/env python3
"""Assemble an evidence-linked DiscoveryGapBench evaluation dossier.

Only supplied artifacts are included. Missing experiment artifacts are reported as
pending; this tool never fabricates metrics or treats absent results as zero.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _load(path: Path | None, label: str) -> dict[str, Any] | None:
    if path is None:
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label} artifact is not readable valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} artifact root must be an object")
    return value


def _protocol_signature(payload: dict[str, Any], label: str) -> tuple[Any, ...]:
    protocol = payload.get("protocol")
    if not isinstance(protocol, dict):
        raise ValueError(f"{label} artifact must contain protocol metadata")
    required = ("benchmark_id", "benchmark_version", "annotation_rubric_version", "corpus_ids", "split", "record_count")
    missing = [key for key in required if key not in protocol]
    if missing:
        raise ValueError(f"{label} protocol missing fields: {', '.join(missing)}")
    corpus_ids = protocol["corpus_ids"]
    if not isinstance(corpus_ids, list) or not corpus_ids or any(not isinstance(x, str) or not x for x in corpus_ids):
        raise ValueError(f"{label} protocol corpus_ids must be non-empty strings")
    count = protocol["record_count"]
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValueError(f"{label} protocol record_count must be positive")
    return (protocol["benchmark_id"], protocol["benchmark_version"],
            protocol["annotation_rubric_version"], tuple(sorted(corpus_ids)),
            protocol["split"], count)


def assemble(*, baseline: dict[str, Any] | None, ablation: dict[str, Any] | None,
             error_analysis: dict[str, Any] | None, manifests: list[dict[str, Any]]) -> dict[str, Any]:
    supplied = [("baseline", baseline), ("ablation", ablation)]
    signatures = [(name, _protocol_signature(payload, name)) for name, payload in supplied if payload is not None]
    if signatures and any(sig != signatures[0][1] for _, sig in signatures[1:]):
        raise ValueError("baseline and ablation artifacts do not share the same benchmark/corpus/split/record-count protocol")

    manifest_ids: set[tuple[str, str]] = set()
    for index, manifest in enumerate(manifests):
        run_id, system_id = manifest.get("run_id"), manifest.get("system_id")
        if not isinstance(run_id, str) or not run_id or not isinstance(system_id, str) or not system_id:
            raise ValueError(f"manifest[{index}] must contain non-empty run_id and system_id")
        key = (run_id, system_id)
        if key in manifest_ids:
            raise ValueError(f"duplicate run manifest for {run_id}/{system_id}")
        manifest_ids.add(key)
        if signatures:
            metadata = manifest.get("benchmark")
            if not isinstance(metadata, dict):
                raise ValueError(f"manifest[{index}].benchmark must be an object")
            expected = signatures[0][1]
            actual = (
                metadata.get("benchmark_id"),
                metadata.get("benchmark_version"),
                metadata.get("annotation_rubric_version"),
                tuple(sorted(metadata.get("corpus_ids", []))) if isinstance(metadata.get("corpus_ids"), list) else None,
                metadata.get("split"),
                metadata.get("evaluated_record_count"),
            )
            if actual != expected:
                raise ValueError(
                    f"manifest[{index}] benchmark/corpus/split/record-count does not match comparison protocol"
                )

    if error_analysis is not None:
        count = error_analysis.get("record_count")
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise ValueError("error analysis record_count must be positive")
        if signatures and count != signatures[0][1][-1]:
            raise ValueError("error analysis record_count does not match comparison protocol")

    sections = {
        "five_system_baselines": "included" if baseline is not None else "pending_artifact",
        "six_configuration_ablations": "included" if ablation is not None else "pending_artifact",
        "record_level_error_analysis": "included" if error_analysis is not None else "pending_artifact",
        "run_provenance_manifests": "included" if manifests else "pending_artifact",
    }
    return {
        "dossier_schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "overall_status": "partial_evidence" if any(v != "included" for v in sections.values()) else "artifacts_assembled_review_required",
        "benchmark_protocol": ({
            "benchmark_id": signatures[0][1][0], "benchmark_version": signatures[0][1][1],
            "annotation_rubric_version": signatures[0][1][2], "corpus_ids": list(signatures[0][1][3]),
            "split": signatures[0][1][4], "record_count": signatures[0][1][5],
        } if signatures else None),
        "sections": sections,
        "baseline_comparison": baseline,
        "ablation_comparison": ablation,
        "error_analysis": error_analysis,
        "run_manifests": manifests,
        "scientific_caveats": [
            "This dossier assembles supplied artifacts; it does not independently validate the underlying experiments.",
            "Missing artifacts are pending, never interpreted as zero scores or completed experiments.",
            "Comparisons are only meaningful for matching benchmark, rubric, corpus snapshot, split, and record count.",
            "Ablation differences are descriptive and do not establish causal independence.",
            "Human annotation quality and adjudication must be established from the source benchmark and its provenance.",
            "Review all source artifacts, configurations, exclusions, uncertainty intervals, and limitations before submission.",
        ],
    }


def render_markdown(dossier: dict[str, Any]) -> str:
    lines = ["# DiscoveryGapBench Evaluation Dossier", "",
             f"- Generated (UTC): {dossier['generated_at_utc']}",
             f"- Overall status: **{dossier['overall_status']}**", ""]
    protocol = dossier.get("benchmark_protocol")
    if protocol:
        lines.extend(["## Evaluation scope", "",
                      f"- Benchmark: {protocol['benchmark_id']} ({protocol['benchmark_version']})",
                      f"- Rubric: {protocol['annotation_rubric_version']}",
                      f"- Corpus IDs: {', '.join(protocol['corpus_ids'])}",
                      f"- Split: {protocol['split']}",
                      f"- Records: {protocol['record_count']}", ""])
    else:
        lines.extend(["## Evaluation scope", "", "No comparison artifact supplied; scope is not established.", ""])
    lines.extend(["## Artifact status", "", "| Section | Status |", "|---|---|"])
    lines.extend(f"| {key.replace('_', ' ')} | {value} |" for key, value in dossier["sections"].items())
    for key, title in (("baseline_comparison", "Five-system baseline comparison"),
                       ("ablation_comparison", "Six-configuration ablation comparison")):
        payload = dossier[key]
        lines.extend(["", f"## {title}", ""])
        if payload is None:
            lines.append("Pending: no source comparison artifact was supplied.")
            continue
        summaries = payload.get("systems") if key == "baseline_comparison" else payload.get("variants")
        if not isinstance(summaries, dict):
            lines.append("Artifact supplied, but expected summary table is unavailable.")
            continue
        lines.extend(["| System / variant | Metrics summary available |", "|---|---|"])
        for name, value in summaries.items():
            lines.append(f"| {name} | {'yes' if isinstance(value, dict) else 'no'} |")
    lines.extend(["", "## Error analysis", ""])
    errors = dossier["error_analysis"]
    if errors is None:
        lines.append("Pending: no record-level error-analysis artifact was supplied.")
    else:
        lines.append(f"Analyzed records: {errors['record_count']}")
        for key, value in errors.get("error_counts", {}).items():
            lines.append(f"- {key.replace('_', ' ')}: {value}")
    lines.extend(["", "## Run provenance", ""])
    if dossier["run_manifests"]:
        lines.extend(f"- {m['run_id']} / {m['system_id']} — code revision: {m.get('code_revision', 'not recorded')}"
                     for m in dossier["run_manifests"])
    else:
        lines.append("Pending: no run manifests supplied.")
    lines.extend(["", "## Scientific caveats", ""])
    lines.extend(f"- {note}" for note in dossier["scientific_caveats"])
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--ablation", type=Path)
    parser.add_argument("--error-analysis", type=Path)
    parser.add_argument("--manifest", action="append", default=[], type=Path)
    parser.add_argument("--json-output", required=True, type=Path)
    parser.add_argument("--markdown-output", required=True, type=Path)
    args = parser.parse_args()
    try:
        dossier = assemble(
            baseline=_load(args.baseline, "baseline"),
            ablation=_load(args.ablation, "ablation"),
            error_analysis=_load(args.error_analysis, "error analysis"),
            manifests=[_load(path, "manifest") for path in args.manifest],
        )
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps(dossier, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        args.markdown_output.write_text(render_markdown(dossier), encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 1
    print(json.dumps({"ok": True, "status": dossier["overall_status"],
                      "sections": dossier["sections"], "json_output": str(args.json_output),
                      "markdown_output": str(args.markdown_output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
