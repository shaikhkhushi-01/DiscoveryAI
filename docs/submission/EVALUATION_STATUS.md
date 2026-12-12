# Scientific Evaluation Status

**Status snapshot:** 2026-12-01 (latest verified evidence)  
**Purpose:** distinguish implemented evaluation tooling, completed public-benchmark measurements, preliminary experiments, and pending scientific validation.

## 0. Live engineering smoke test (2026-11-28)

The deployed public Explore workflow was manually exercised with the question: “What is the masked language modeling objective used in BERT, and how does it help the model learn bidirectional representations?”

Observed result:
- The API generated an answer from 8 retrieved evidence passages.
- The answer cited the BERT paper's masked-language-modeling objective and bidirectional-context explanation.
- Citation links navigated to the corresponding evidence passages in the page; the user confirmed that the passage scroll behavior worked.

This is a single functional smoke test over the current indexed corpus. It is not a benchmark evaluation, does not establish answer accuracy across a representative question set, and does not validate research-gap novelty.

## 1. DiscoveryGapBench evaluation tooling

Implemented in the repository:

- Versioned benchmark schema, validation, annotation rubric, and adjudication requirements.
- Evaluation runner for adjudicated gold records with prediction coverage and provenance checks.
- Gap-status accuracy, macro-F1, confusion matrix, evidence precision/recall/F1, stance accuracy, and rating MAE.
- Bootstrap confidence intervals where sample size permits.
- Five-system baseline harness: LLM-only, vector RAG, GraphRAG, hybrid retrieval, and full DiscoveryAI.
- Six planned configurations: full system and five component ablations (without vector retrieval, graph retrieval, Research Critic, temporal signals, or Discovery Score).
- Expert-agreement analysis and reproducibility metadata.

These are implemented evaluation tools, not completed experiments.

## 2. Public benchmark: QASPER

QASPER is a separate public scientific question-answering/evidence benchmark. It does **not** measure research-gap discovery and does not replace DiscoveryGapBench expert validation.

### Prepared dataset

Prepared version: QASPER v0.3.0.

- 1,585 papers
- 5,049 questions
- 81,550 normalized text chunks

| Split | Papers | Questions | Chunks |
|---|---:|---:|---:|
| Train | 888 | 2,593 | 47,770 |
| Validation | 281 | 1,005 | 13,547 |
| Test | 416 | Not used in the reported results | 20,233 |

Gold references are kept separate from generator inputs. Results below are validation results only; no held-out test result is claimed.

### Extractive answer/evidence evaluation

All 1,005 validation questions received predictions.

| Metric | Result |
|---|---:|
| Answer F1 | 0.0753 |
| Evidence F1 | 0.1582 |
| Missing predictions | 0 |

Answer F1 by question type:

| Type | F1 |
|---|---:|
| Extractive | 0.0938 |
| Abstractive | 0.0927 |
| Boolean | 0.0008 |
| None | 0.0000 |

The evaluator is adapted from the AllenAI QASPER LED baseline evaluator, pinned to source revision `afd0fb96bf78ce8cd8157639c6f6a6995e4f9089`.

### Text-evidence retrieval at k=5

| Metric | Extractive | Gemini LLM-RAG (incomplete) |
|---|---:|---:|
| Recall@5 | 0.4094 | Historical partial run: 0.1865 (not current/full validation) |
| Precision@5 | 0.1275 | Historical partial run: 0.0538 (not current/full validation) |
| MRR@5 | 0.3081 | Historical partial run: 0.2327 (not current/full validation) |
| nDCG@5 | 0.2946 | Historical partial run: 0.1893 (not current/full validation) |

Evidence mapping and coverage:

- 1,882 unique gold text-evidence entries; 1,782 mapped to normalized chunks; 100 unmatched.
- Gold text-evidence chunk coverage: 94.69%.
- 253 figure/table evidence entries excluded from text retrieval metrics.
- Extractive: 1,005 predictions; 888 questions evaluated; 5,009 returned paragraphs, all exact matches to corpus chunks.
- Gemini LLM-RAG historical partial artifact: 663 predictions; 342 missing; 888 questions evaluated; 603 with retrievable gold; 658 questions returned zero evidence; 473 returned paragraphs, all exact matches to corpus chunks. This is superseded by the newest generation artifact (495/1,005 predictions) and is not a current complete evaluation.

**Interpretation limits:**

1. Gemini LLM-RAG is incomplete. The evaluator assigns zero to missing predictions; its aggregate scores are not a complete validation result.
2. Both modes use the same BM25 retrieval function. This is not a comparison of two independent retrieval algorithms.
3. Relevance is exact paragraph-text matching within the same paper, not semantic relevance.
4. Metrics are conditional on gold text evidence being represented in normalized chunks.
5. A 100% exact chunk-match rate verifies corpus membership, not relevance or answer correctness.

### Gemini answer-generation smoke test

A separate five-question smoke test produced Answer F1 0.2751 and Evidence F1 0.2800 (5/5 predictions). This is a pipeline smoke test, not a representative benchmark result and must not be compared directly with the 1,005-question extractive evaluation.

### Report artifacts

- `data/benchmarks/qasper/reports/validation_extractive_metrics.json`
- `data/benchmarks/qasper/reports/validation_extractive_retrieval_metrics.json`
- `data/benchmarks/qasper/reports/validation_llm_rag_retrieval_metrics.json`
- `data/benchmarks/qasper/reports/validation_llm_rag_smoke_metrics.json`

The benchmark dataset and prediction files are local/ignored where applicable; do not imply that all raw data or predictions are committed to GitHub.

## 3. DiscoveryGapBench scientific validation: pending

Not yet established:

- A populated, independently annotated and adjudicated DiscoveryGapBench.
- A frozen corpus snapshot and verified provenance for all benchmark records.
- Valid prediction artifacts for all five baselines and six planned configurations.
- Measured baseline or ablation results.
- Agreement statistics from two real independent annotators.
- Held-out test error analysis.

QASPER results do not establish that DiscoveryAI identifies research gaps, generates novel hypotheses, or outperforms research-discovery systems.

## 4. Required next steps

### QASPER
1. Resolve Gemini provider quota/availability constraints.
2. Complete all remaining validation predictions.
3. Re-run answer and evidence evaluation on the complete prediction set.
4. Archive model/provider, prompt, retrieval configuration, code revision, and run metadata.
5. Keep the held-out test split untouched until configuration freeze.

### DiscoveryGapBench
1. Freeze corpus snapshot and search protocol.
2. Populate records with paper/document/chunk provenance.
3. Obtain two independent qualified annotations per record and adjudicate disagreements.
4. Freeze train/validation/test splits with leakage controls.
5. Generate all baseline and ablation predictions under identical conditions.
6. Run evaluation, agreement, and per-record error analysis.
7. Archive run manifests, predictions, reports, and code revision.

## 6. Completion tracker

| Work item | Current state | Evidence and remaining work |
|---|---|---|
| QASPER dataset preparation | Complete | QASPER v0.3.0 normalization, split isolation, gold/input separation, and checksums are documented. |
| QASPER extractive validation | Complete | 1,005/1,005 predictions; Answer F1 0.0753 and Evidence F1 0.1582. This is not an LLM-RAG or research-gap result. |
| QASPER Gemini LLM-RAG | Partial; latest artifact supersedes older snapshot | 495/1,005 unique predictions in latest verified artifact (run 46596030503); 510 remain. Gemini HTTP 429 stopped generation. |
| DiscoveryGapBench tooling | Implemented | Schema, rubric, adjudication-aware runner, provenance checks, metrics, and manifest tooling exist. |
| Expert annotations | Pending | No populated, independently annotated and adjudicated gold set is evidenced. Need two qualified annotators and adjudication. |
| Five-system baselines | Harness implemented; experiments pending | Need real predictions for LLM-only, vector RAG, GraphRAG, hybrid retrieval, and full DiscoveryAI on identical records. |
| Ablation studies | Harness implemented; experiments pending | Need controlled predictions for all six configurations and comparable evaluation. |
| Error analysis | Pending | Need held-out predictions and per-record review of false positives, unsupported claims, evidence failures, and disagreements. |
| Reproducible final report | Pending | Need frozen corpus, annotations, predictions, configs, code revision, metrics, uncertainty, and limitations archived together. |

**Execution constraint:** the remaining Gemini LLM-RAG predictions depend on provider quota/availability. Code cannot create quota. Resume the existing run after quota is available; do not restart from zero or commit API credentials.

## 7. Research integrity and release rule

- Scope novelty statements to a named corpus snapshot and search protocol.
- Preserve provenance from claims to papers, documents, and chunks.
- Include contradictory evidence and uncertainty.
- Keep annotations, adjudication, and held-out labels separate.
- Record model/provider/version, prompt, embedding, retrieval configuration, code revision, corpus, benchmark, split, and random seed.
- Report negative results and limitations; do not tune on held-out test data.
- Do not claim DiscoveryGapBench performance, baseline superiority, ablation effects, or expert agreement until the required real artifacts have been evaluated.

**Overall status:** evaluation tooling is implemented and preliminary QASPER validation experiments exist. Complete Gemini validation, DiscoveryGapBench expert validation, and controlled baseline/ablation experiments remain pending.


## 8. Latest verification — 2026-12-01

The previous 663-prediction figure describes an earlier artifact and is not the current resume point. The newest GitHub Actions run is 46596030503 (commit 77a66b23f771050c02e1e0f0f881dd8caccccc0e). Its uploaded artifact 15461846168 was downloaded and inspected: predictions/validation.llm_rag.jsonl contains 495 lines and 495 unique question IDs. The generator restored 492 predictions from the previous artifact and saved three more before Gemini returned HTTP 429. Therefore 510 of 1,005 validation predictions remain. The artifact was uploaded successfully; answer/evidence and retrieval evaluators did not run because generation did not complete.

The latest main-branch CI run 46595678968 completed successfully on the same commit. This confirms the configured CI jobs passed for that revision; it is not proof of live external-service health or scientific validation.

## 9. Portfolio completion tracker — current

| Workstream | Verified state | Remaining |
|---|---|---|
| QASPER dataset + extractive baseline | Complete; 1,005/1,005 validation questions, Answer F1 0.0753, Evidence F1 0.1582 | Keep test split locked. |
| QASPER Gemini LLM-RAG | Partial; 495/1,005 unique predictions in latest artifact; HTTP 429 | Resume from run 46596030503 after quota is available; then run evaluators and error analysis. |
| DiscoveryGapBench design/tooling | Implemented: schema, rubric, adjudication-aware evaluator, provenance validation, metrics, baseline/ablation harnesses | No expert gold records available in repository evidence. |
| DiscoveryGapBench actual scoring | Not run | A weak-label dataset may support a separate exploratory text-similarity analysis only; it cannot be scored as gold. |
| Human validation | Not conducted | Explicitly disclose; do not claim agreement or adjudication. |
| Five-system baselines | Harness exists; no valid prediction artifacts found | Need same-record independently generated predictions. |
| Six ablations | Harness exists; no valid prediction artifacts found | Need six controlled independent runs and paired comparison. |
| Error analysis | Tooling exists; no complete held-out predictions to analyze | Run after valid predictions exist; classify unsupported claims, missed evidence, contradictions, and failure types. |
| Research report | Draft and protocol documentation exist | Add measured results only after experiments; report negative results and uncertainty. |
| GitHub CI | Latest main CI run 46595678968 passed | Continue monitoring future commits. |
| Live backend/frontend | URLs and demo journey documented; this check did not independently verify current live responses | Recheck API health, dependency health, frontend load, and end-to-end demo. |
| Presentation package | Project, architecture, evaluation status, presentation outline, and demo script exist | Finalize evidence-backed slides, live demo fallback, reproducibility appendix, and technical-defence answers. |

**Current defensible claim:** DiscoveryAI has a deployed research prototype, passing main-branch CI on the latest verified revision, a manually verified single-question evidence-citation demo (28 Nov 2026), and a completed QASPER v0.3.0 BM25 extractive validation comparison. DiscoveryGapBench expert validation, five-system experiments, six ablations, and full Gemini LLM-RAG validation are not complete.

**Important separation:** The Mendeley weak-label corpus is LLM-inferred and lacks expert adjudication and traceable full-text evidence. Any experiment using it must be titled weak-label exploratory text-similarity analysis and must not be presented as DiscoveryGapBench performance, evidence-grounded retrieval accuracy, or research-gap discovery effectiveness.

**Overall status:** Engineering evaluation tooling and the QASPER extractive validation are complete. QASPER LLM-RAG is partial and quota-blocked. DiscoveryGapBench human validation and controlled baseline/ablation experiments remain pending; deployment re-verification and final portfolio defence preparation remain to be done.


## 10. DiscoveryGapBench / baselines / ablations execution audit — 2026-12-01

A repository-tree and artifact audit was performed against `main`. The following are the actual findings, not planned outcomes:

- No populated `data/evaluation/discovery_gap_bench.json` is present in the tracked repository.
- No source CSV or imported JSON artifact for the Mendeley weak-label dataset is present in the tracked repository. The importer and exploratory TF-IDF script exist, but the input data required to execute them is absent.
- No independently annotated or adjudicated DiscoveryGapBench records are present.
- No valid prediction artifacts for the five baseline systems or six ablation variants are present.
- The end-to-end Phase 4 runner requires an adjudicated benchmark and a live backend/provider/index environment. It is designed to stop rather than manufacture labels or predictions.
- Consequently, no DiscoveryGapBench scores, baseline rankings, ablation deltas, expert agreement statistics, or held-out error-analysis findings can currently be reported.

### Available external weak-label resource

The Mendeley V2 dataset (DOI `10.17632/px9xd7tw8n.2`) describes 3,326 arXiv papers with LLM-generated limitation, research-gap, and importance text. Its own documentation states that labels were generated from title/abstract and were not human-expert validated. The repository importer deliberately marks it `not_gold_benchmark_compatible`. It is suitable only for a separate weak-label exploratory text-similarity/label-transfer experiment. It has no full-text evidence or document/chunk provenance, so it cannot support evidence-grounded DiscoveryGapBench metrics.

### Work that is ready to execute once the missing inputs exist

1. Download and checksum the Mendeley V2 source CSV; run `scripts/evaluation/import_weak_label_research_gap_dataset.py`.
2. Run `scripts/evaluation/weak_label_exploratory_baseline.py` on the fixed train-to-validation split first; report lexical overlap and nearest-neighbour similarity only as weak-label descriptive results.
3. Keep DiscoveryGapBench separate. Populate a corpus-linked benchmark and obtain two independent annotations plus adjudication before scoring.
4. Generate five independently produced same-record baseline predictions and six independently executed ablation configurations; do not copy/relabel outputs.
5. Run the evaluator and per-record error analysis only after those artifacts exist.

**No new empirical score is claimed in this audit.** The external dataset file is not present in the GitHub repository or the available run artifacts, and this session cannot truthfully report a completed execution without that input. Human annotation, adjudication, and configured live model/index services are also external prerequisites.



## 2026-12-01: Mendeley V2 weak-label exploratory run

The uploaded Mendeley Research Gap Discovery Dataset V2 CSV was validated (3,326 unique records; train/validation/test = 2,660/333/333; no duplicate paper IDs, empty required fields, or exact duplicate abstracts). Source CSV SHA-256: `931087b5c839cc509cae6c9f0fd7eb56ecc67532edcb9b73ebb3d92baf5d1cc0`.

A TF-IDF unigram/bigram nearest-neighbour label-transfer experiment was run with train-only fitting and separate validation/test evaluation. Validation: token F1 0.1937, ROUGE-L F1 0.1602, mean nearest-neighbour cosine 0.1462 (n=333). Test: token F1 0.1981, ROUGE-L F1 0.1637, mean nearest-neighbour cosine 0.1483 (n=333). Seven test records (2.1%) had zero token overlap. Generator/category subgroup summaries and additional error analysis are in [WEAK_LABEL_EXPLORATORY_RESULTS.md](../../research/WEAK_LABEL_EXPLORATORY_RESULTS.md).

**Interpretation boundary:** these are lexical label-transfer scores against LLM-generated, non-adjudicated labels. They are not expert accuracy, evidence-grounded retrieval quality, or DiscoveryAI research-gap discovery performance. The dataset has no expert adjudication or traceable full-text chunk evidence. This run does not unblock the five-system Phase 4 baselines, six ablations, or adjudicated DiscoveryGapBench evaluation; those remain pending. No human validation is claimed.


## 2026-12-01: weak-label retrieval comparison

Compared three abstract-retrieval variants on the same 2,660-paper training pool and fixed 333-paper validation/test splits: (1) unigram/bigram TF-IDF cosine, (2) Okapi BM25, and (3) 256-dimensional train-fitted TruncatedSVD over TF-IDF (dense LSA). Test token F1 / ROUGE-L F1: TF-IDF 0.1981 / 0.1637; BM25 0.1990 / 0.1667; dense LSA 0.2061 / 0.1740. Paired bootstrap intervals versus TF-IDF show BM25 differences include zero; dense LSA has a small positive ROUGE-L difference (+0.0103, 95% interval [+0.0012, +0.0195]), while its Token F1 interval includes zero. Full methods, validation metrics, paired intervals, and limitations are in [WEAK_LABEL_RETRIEVAL_COMPARISON.md](../../research/WEAK_LABEL_RETRIEVAL_COMPARISON.md).

**Important:** dense LSA is a low-rank TF-IDF representation, not a pretrained neural embedding model. A true pretrained embedding retrieval experiment remains unrun. These metrics compare lexical reproduction of LLM-inferred weak labels, not expert-validated accuracy or research-gap discovery effectiveness. Phase 4 baselines, ablations, and adjudicated DiscoveryGapBench remain pending.
