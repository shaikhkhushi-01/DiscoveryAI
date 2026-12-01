# Weak-label exploratory results: TF-IDF nearest-neighbour label transfer

**Status:** exploratory weak-label only; not a gold evaluation.  
**Source:** Mendeley Research Gap Discovery Dataset V2, DOI 10.17632/px9xd7tw8n.2.  
**Uploaded CSV SHA-256:** `931087b5c839cc509cae6c9f0fd7eb56ecc67532edcb9b73ebb3d92baf5d1cc0`.

## Scope

This experiment tests whether a simple abstract-similarity method can reproduce wording in the dataset's LLM-inferred Research Gap field. It does not test scientific correctness, novelty, evidence grounding, or DiscoveryAI research-gap discovery effectiveness.

## Dataset validation

The uploaded CSV passed the repository importer's required-field and row-level validation.

| Check | Result |
|---|---:|
| Records | 3,326 |
| Unique paper IDs | 3,326 |
| Duplicate paper IDs | 0 |
| Empty required fields | 0 |
| Exact duplicate abstracts | 0 |
| Train / validation / test | 2,660 / 333 / 333 |
| Published date range | 2026-03-16 to 2026-07-17 |
| mistral-small-latest | 3,117 |
| llama-3.3-70b-versatile | 209 |
| Own-work heuristic true / false | 136 / 3,190 |

All labels are LLM-generated from title and abstract, not expert-validated or adjudicated. No full-text evidence spans or chunk IDs are supplied. The splits are random, not chronological.

## Method

- Input: abstract only.
- Fit: train split only (2,660 records).
- Vectorization: word unigram/bigram TF-IDF, English stop words, min_df=2, max_features=100,000, sublinear TF.
- Prediction: copy the Research Gap label of the most cosine-similar training abstract.
- Metrics: token F1 and ROUGE-L F1 against the held-out LLM-inferred label; mean nearest-neighbour cosine similarity.
- Checks: no paper-ID overlap or exact normalized-abstract overlap between train and either evaluation split.
- Validation was run before the fixed method was evaluated on test; no test-driven tuning.

## Results

| Split | Train n | Evaluation n | Token F1 mean | ROUGE-L F1 mean | Cosine similarity mean |
|---|---:|---:|---:|---:|---:|
| Validation | 2,660 | 333 | 0.1937 | 0.1602 | 0.1462 |
| Test | 2,660 | 333 | 0.1981 | 0.1637 | 0.1483 |

### Test results by generator model

| Generator | n | Token F1 | ROUGE-L F1 | Cosine similarity |
|---|---:|---:|---:|---:|
| mistral-small-latest | 311 | 0.1984 | 0.1649 | 0.1499 |
| llama-3.3-70b-versatile | 22 | 0.1939 | 0.1472 | 0.1257 |

The generator subgroup sizes are highly imbalanced (311 vs 22); this is descriptive, not a reliable model ranking.

### Largest test categories

| Category | n | Token F1 | ROUGE-L F1 | Cosine similarity |
|---|---:|---:|---:|---:|
| cs.CL | 68 | 0.2079 | 0.1667 | 0.1482 |
| cs.CV | 55 | 0.1797 | 0.1511 | 0.1465 |
| cs.LG | 49 | 0.1814 | 0.1495 | 0.1360 |
| cs.AI | 30 | 0.2000 | 0.1674 | 0.1217 |
| cs.RO | 28 | 0.2111 | 0.1683 | 0.1663 |
| cs.IR | 21 | 0.2425 | 0.2029 | 0.1651 |
| cs.HC | 19 | 0.2271 | 0.2026 | 0.1371 |
| cs.NE | 17 | 0.2207 | 0.1719 | 0.1829 |

## Error analysis

On the 333 test records, 7 (2.1%) had zero token overlap. Median token F1 was 0.1860 (IQR 0.1176–0.2712); median ROUGE-L F1 was 0.1395; median nearest-neighbour cosine similarity was 0.1361 (range 0.0691–0.3382).

This shows that a nearest abstract can be retrieved yet its copied label can have no token overlap with the held-out generated label. The method is sensitive to topical/lexical mismatch and generator phrasing. High lexical overlap likewise does not establish truth or usefulness. No human qualitative error adjudication was performed.

## Limitations and claims boundary

1. Targets are LLM-inferred weak labels, not expert ground truth.
2. No full-text evidence, document/chunk provenance, or adjudication is available.
3. Token F1 and ROUGE-L measure lexical overlap, not semantic equivalence, novelty, factuality, or scientific importance.
4. Generator and category distributions are imbalanced; subgroup estimates are descriptive.
5. Random splits do not support chronological generalization.
6. This is a simple label-transfer retrieval baseline, not a generative model or full DiscoveryAI pipeline.
7. No confidence intervals, significance tests, or human error review were conducted.
8. No majority/random, BM25, embedding, LLM-only, GraphRAG, hybrid, or full DiscoveryAI comparison was run.

**Conclusion:** the baseline reproduced some lexical content of weak labels (test token F1 0.1981; ROUGE-L F1 0.1637). These are not accuracy, expert agreement, evidence-grounded retrieval, or research-gap discovery scores. The Phase 4 five-system baselines, six ablations, and adjudicated DiscoveryGapBench evaluation remain blocked and unrun.

## Reproducibility

Implementation: `scripts/evaluation/import_weak_label_research_gap_dataset.py` and `scripts/evaluation/weak_label_exploratory_baseline.py`. Protocol: `research/weak_label_exploratory_baseline_protocol.md`. Full per-record JSON outputs were generated locally and are not committed.


## Test-set error analysis

A separate error analysis was completed for the 333-record test split. Token F1 was below 0.10 for 67 records (20.1%) and exactly zero for 7 (2.1%). Spearman association between nearest-neighbour cosine similarity and token F1 was weak (rho=0.105, p=0.0558); cosine similarity therefore should not be treated as a reliable proxy for gap-label overlap. Three zero-overlap examples and one high-overlap example, category observations, and controlled next-step recommendations are documented in [WEAK_LABEL_TFIDF_ERROR_ANALYSIS.md](WEAK_LABEL_TFIDF_ERROR_ANALYSIS.md). These are descriptive checks against LLM-generated labels, not human-adjudicated error labels.
