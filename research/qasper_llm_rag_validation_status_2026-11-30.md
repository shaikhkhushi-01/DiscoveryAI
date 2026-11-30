# QASPER LLM-RAG validation status — 2026-11-30

## Executive status

**Status: INCOMPLETE — partial generation only.** The QASPER v0.3.0 validation dataset and deterministic BM25 extractive benchmark are already prepared and documented in `phase2_qasper_closeout_2026-11-22.md`. This addendum tracks the separate Gemini-backed LLM-RAG run. It does not replace or revise the completed extractive baseline results.

## Verified run state

- Workflow: `QASPER LLM-RAG Validation`
- Latest run: [46250237830](https://github.com/shaikhkhushi-01/DiscoveryAI/actions/runs/46250237830)
- Run result: failed during prediction generation after Gemini returned HTTP 429 (quota/rate limit).
- The job log records progress through 460/1,005 before the quota stop.
- The workflow artifact was uploaded successfully. The subsequent resume workflow's artifact restoration logic reported 467 unique prediction records restored. Use the artifact itself as the authoritative source when resuming; do not infer completion from the last progress log line.
- Approximate remaining work based on 467 restored unique IDs: 538 predictions.
- No later QASPER LLM-RAG workflow run was present in the repository Actions history when this status was checked on 2026-11-30.

## Five deliverables

| Deliverable | Status | Evidence / blocker |
|---|---|---|
| 1. Generate all 1,005 LLM-RAG predictions | **Blocked / partial** | 467 unique saved predictions; remaining generation stopped by Gemini HTTP 429. |
| 2. Answer and evidence F1 evaluation | **Pending for LLM-RAG** | The workflow only runs evaluators after generation succeeds. Do not substitute smoke-test metrics for the full validation result. |
| 3. Retrieval evaluation | **Pending for LLM-RAG** | The full LLM-RAG retrieval report was not produced because generation failed. |
| 4. Compare LLM-RAG against extractive baseline | **Pending** | The existing BM25 abstract-only/full-text comparison is complete, but it is not an LLM-RAG comparison. A valid LLM-RAG comparison requires complete predictions and aligned evaluation conditions. |
| 5. Final LLM-RAG research report and error analysis | **Pending** | Must be generated from complete prediction and evaluator artifacts. |

## Existing completed QASPER results — separate baseline

The deterministic BM25 extractive validation results already recorded in the Phase 2 closeout are:

| Metric | Abstract-only | Full-text |
|---|---:|---:|
| Answer F1 | 0.056412 | 0.075259 |
| Evidence F1 | 0.010945 | 0.158153 |

These values are **not** Gemini LLM-RAG results and must not be presented as such. QASPER evaluates scientific-paper question answering and evidence selection; it does not directly establish research-gap novelty or autonomous discovery quality.

## Safe continuation procedure

1. Preserve the existing partial artifact from run `46250237830`.
2. Check Gemini model-specific request/day limits and embedding limits in the provider dashboard before dispatch. A short wait does not guarantee that a daily quota has reset.
3. Dispatch `.github/workflows/qasper-llm-rag-validation.yml` with `top_k=5` and `resume_run_id=46250237830`.
4. Confirm the resumed artifact contains exactly 1,005 unique question IDs before treating generation as complete.
5. Run answer/evidence F1 and retrieval evaluation on the same complete validation set.
6. Compare against the already documented extractive baseline only after checking dataset snapshot, question coverage, retrieval settings, and evaluation denominators.
7. Publish aggregate metrics, missing/extra counts, artifact hashes, and error analysis. Clearly label all limitations.

## Integrity rules

- Never fabricate or extrapolate missing predictions.
- Never report partial-run metrics as full 1,005-question validation.
- Never conflate the extractive BM25 baseline with the Gemini LLM-RAG system.
- Keep the QASPER test split locked; this workflow is validation-only.
- Preserve raw predictions and reports as workflow artifacts; do not commit dataset papers, gold references, or per-question outputs to the repository.
