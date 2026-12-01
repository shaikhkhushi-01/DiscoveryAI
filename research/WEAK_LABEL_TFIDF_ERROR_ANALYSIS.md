# TF-IDF weak-label baseline: test-set error analysis

**Experiment:** Mendeley Research Gap Discovery Dataset V2, fixed TF-IDF cosine nearest-neighbour label transfer.  
**Evaluation split:** test (n=333); training pool n=2,660.  
**Interpretation:** lexical agreement with LLM-inferred reference text only; not gold-standard correctness.

## Error distribution

| Measure | Result |
|---|---:|
| Token F1 mean | 0.1981 |
| Token F1 median (IQR) | 0.1860 (0.1176–0.2712) |
| ROUGE-L F1 median | 0.1395 |
| Nearest-neighbour cosine median | 0.1361 |
| Token F1 = 0 | 7 / 333 (2.1%) |
| Token F1 < 0.10 | 67 / 333 (20.1%) |
| Token F1 ≥ 0.30 | 58 / 333 (17.4%) |

The low-overlap group is substantial: about one in five test cases has token F1 below 0.10. The method often finds a topically similar abstract but copies a research-gap statement that does not share much wording with the held-out LLM-generated target.

## Does abstract similarity predict label overlap?

Spearman rank correlation between nearest-neighbour cosine similarity and token F1 was 0.105 (p=0.0558); for ROUGE-L F1 it was 0.103 (p=0.0601). These are weak positive associations and do not cross the conventional 0.05 threshold in this sample.

The cosine-similarity quartiles also do not show a clean monotonic rise in lexical overlap:

| Similarity quartile | n | Mean cosine | Mean token F1 | Mean ROUGE-L F1 |
|---|---:|---:|---:|---:|
| Q1 (lowest) | 84 | 0.1024 | 0.1768 | 0.1434 |
| Q2 | 83 | 0.1267 | 0.2152 | 0.1833 |
| Q3 | 83 | 0.1506 | 0.1922 | 0.1560 |
| Q4 (highest) | 83 | 0.2138 | 0.2084 | 0.1723 |

This suggests abstract-level lexical similarity is not a dependable proxy for similarity of the generated gap statements. Correlation and quartile summaries are descriptive; they do not establish causation.

## Concrete zero-overlap cases

All examples below have token F1 = 0 and ROUGE-L F1 = 0 despite a nearest-neighbour being returned.

| Test paper ID | Cosine similarity | Reference gap (short excerpt) | Copied nearest-neighbour gap (short excerpt) |
|---|---:|---|---|
| 2607.13380v1 | 0.1843 | “Prior weight-feedback methods in Predictive Coding omitted normalization gain corrections…” | “Existing synthetic benchmarks overestimate FF's scalability…” |
| 2607.10951v1 | 0.1754 | “Existing diffusion frameworks … lack a unified theoretical foundation…” | “The paper does not address how the derived identities generalize…” |
| 2607.13491v1 | 0.1713 | “Existing residual scaling rules … do not account for parameter reuse…” | “There is a lack of effective latent CoT approaches…” |

These cases illustrate topic-level retrieval mismatch: a moderately similar abstract can still be associated with a gap statement about a different technical limitation. This is an illustrative reading of the stored weak labels, not human-verified scientific error annotation.

## Strong lexical-overlap case

Paper `2606.15523v1` had token F1 0.6531 and ROUGE-L F1 0.5714. Its reference and copied prediction both discuss missing automated quantization/pruning frameworks for Spiking Vision Transformers, with shared phrases such as “There is a lack of automated” and “tailored for SViTs”. This is high wording overlap, but does not prove either statement is scientifically correct.

## Category observations

Among the larger test categories, mean token F1 ranged from 0.1797 (cs.CV, n=55) to 0.2425 (cs.IR, n=21). The largest categories were cs.CL (n=68), cs.CV (n=55), and cs.LG (n=49). Smaller categories have too few records for robust ranking; category differences may also reflect label style and topic composition rather than method quality.

## Error interpretation and next experiments

1. **Retrieval mismatch:** nearest abstract similarity is only weakly associated with target-label overlap. A stronger retrieval representation or reranking could be investigated, but must be evaluated on the same frozen split.
2. **Label phrasing variance:** independently generated gap statements can describe related ideas with different vocabulary; lexical metrics undercount semantic similarity.
3. **Potential target noise:** the reference is itself an LLM inference from title/abstract, not an adjudicated label. A low score may reflect a poor transfer, a different but plausible gap formulation, or noise in the source label. This experiment cannot distinguish these.
4. **Recommended controlled comparisons:** run BM25 and a fixed embedding retrieval baseline on the same train/test partitions; add a simple majority/constant-label baseline only with a clearly defined target; report identical metrics and no test-based tuning.
5. **Human review remains separate:** a small, blinded expert review would be needed to judge semantic relevance or scientific validity. No such review is claimed here.

## Boundary of claims

This analysis does not validate the research gaps, measure novelty, measure evidence grounding, or evaluate the full DiscoveryAI pipeline. It is an error analysis of lexical label transfer against non-adjudicated LLM-generated targets only.
