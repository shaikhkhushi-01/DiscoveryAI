# Weak-label retrieval comparison: TF-IDF vs BM25 vs dense LSA

**Status:** completed exploratory comparison against non-adjudicated LLM-generated labels; not a gold evaluation.  
**Source:** Mendeley Research Gap Discovery Dataset V2, DOI 10.17632/px9xd7tw8n.2.  
**CSV SHA-256:** `931087b5c839cc509cae6c9f0fd7eb56ecc67532edcb9b73ebb3d92baf5d1cc0`  
**Partitions:** train 2,660; validation 333; test 333.

## Research question

Does changing abstract retrieval from the TF-IDF baseline to BM25 or a dense low-rank representation improve lexical reproduction of the dataset's LLM-inferred Research Gap text?

## Methods

All methods use only the training abstracts as retrieval corpus and copy the Research Gap text from the single nearest training paper.

1. **TF-IDF:** word unigram/bigram TF-IDF cosine; English stop words; min_df=2; max_features=100,000; sublinear TF. This matches the previously reported baseline.
2. **BM25:** Okapi BM25 over unigram tokens, English stop words, k1=1.5, b=0.75.
3. **Dense LSA:** fit TruncatedSVD (256 dimensions, random_state=42) on train-only TF-IDF vectors, then cosine similarity in the dense low-rank space. This is a latent semantic / dense lexical representation, **not a pretrained neural sentence embedding model**.

Validation was evaluated before the fixed methods were evaluated on the test split. The vectorizer, BM25 parameters and LSA dimensionality were not tuned on test. Paper-ID and exact normalized-abstract overlap checks passed for both evaluation splits.

## Results

### Validation split

| Method | n | Token F1 | ROUGE-L F1 | Zero token overlap |
|---|---:|---:|---:|---:|
| TF-IDF | 333 | 0.1937 | 0.1602 | 4 |
| BM25 | 333 | 0.1941 | 0.1635 | 7 |
| Dense LSA | 333 | 0.1997 | 0.1674 | 9 |

### Held-out test split

| Method | n | Token F1 | ROUGE-L F1 | Zero token overlap |
|---|---:|---:|---:|---:|
| TF-IDF | 333 | 0.1981 | 0.1637 | 7 |
| BM25 | 333 | 0.1990 | 0.1667 | 7 |
| Dense LSA | 333 | **0.2061** | **0.1740** | 5 |

Dense LSA has the highest mean lexical-overlap scores in this run. Its absolute gain over TF-IDF is +0.0080 Token F1 and +0.0103 ROUGE-L F1. BM25's gains are much smaller (+0.0009 and +0.0030).

Retrieval scores themselves are method-specific (BM25's raw score is unbounded; TF-IDF and LSA use cosine similarity), so they are not compared numerically across methods.

## Paired uncertainty analysis

A paired bootstrap over the same 333 test records (20,000 resamples; seed 20261201) estimated metric differences relative to TF-IDF:

| Method vs TF-IDF | Metric | Mean difference | 95% bootstrap interval |
|---|---|---:|---:|
| BM25 | Token F1 | +0.0009 | [-0.0099, +0.0116] |
| BM25 | ROUGE-L F1 | +0.0030 | [-0.0069, +0.0128] |
| Dense LSA | Token F1 | +0.0080 | [-0.0020, +0.0181] |
| Dense LSA | ROUGE-L F1 | +0.0103 | [+0.0012, +0.0195] |

Interpretation: BM25 does not show a clear improvement over TF-IDF in these paired intervals. Dense LSA shows a small positive ROUGE-L difference in this sample, while its Token F1 interval includes zero. These intervals are descriptive and do not establish broad superiority or scientific validity.

## Conclusion

For reproducing the dataset's weak-label phrasing, dense LSA is the strongest of these three tested retrieval variants on the held-out split, but the gains are modest. BM25 is essentially tied with TF-IDF. A pretrained neural embedding model has **not** yet been evaluated; dense LSA must not be presented as one.

## Limitations

- Research Gap targets are LLM-generated from titles/abstracts, not human expert validated or adjudicated.
- Token F1 and ROUGE-L measure lexical overlap, not semantic correctness, scientific novelty, factuality, or research usefulness.
- No full-text evidence spans, document/chunk provenance, or evidence-grounded retrieval are assessed.
- The supplied splits are random, not chronological.
- LSA is a low-rank TF-IDF representation, not a pretrained neural embedding model.
- Single-neighbour transfer is a simple retrieval baseline; no reranking or multi-document synthesis is tested.
- No human qualitative assessment or significance claims beyond the paired bootstrap intervals is made.

## Reproducibility

Implementation: `scripts/evaluation/compare_weak_label_retrievers.py`.  
Machine-readable predictions and subgroup summaries: generated locally; not committed to the repository.  
The full test-set error analysis is in `WEAK_LABEL_TFIDF_ERROR_ANALYSIS.md`.

**Claim boundary:** these results are weak-label text-transfer metrics only. They are not expert accuracy, evidence-grounded retrieval quality, or DiscoveryAI research-gap discovery effectiveness. Phase 4 five-system baselines, six ablations and the adjudicated DiscoveryGapBench evaluation remain pending.
