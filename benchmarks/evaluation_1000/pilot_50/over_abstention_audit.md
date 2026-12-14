# Over-Abstention & Artificially Low Hallucination Audit (`28 / 50` Papers)

**Scope:** Read-only audit of `checkpoint_results.json` (`28` completed papers: `224` answerable + `56` unanswerable = `280` questions/strategy) using corrected `extract_delivered_claims` accounting. No optimizations implemented; `resume_state.json` preserved at `28/50`.

---

## 1. Executive Conclusion
The Proposed Framework demonstrates **genuine evidence-grounded answering**, **not** trivial refusal, **but** suffers from a measurable **over-abstention penalty** caused primarily by lexical retrieval misses rather than excessive `ConfidenceFilter` rejection:
1. **Genuine Grounding Advantage:** Proposed delivered **`178` fully supported answerable responses (`79.46%`)**, outperforming every baseline in fully supported answers (`116–130`, `51.79%–58.04%`), with **`304 / 304` (`100%`)** delivered claims traceable to source excerpts and **`56 / 56` (`100.0%`)** unanswerable abstention recall (vs. `0.00%–3.57%` for baselines).
2. **Over-Abstention Penalty (`20.54%` False Abstention Rate):** Proposed abstained on **`46 / 224`** answerable questions (`cov = 79.46%` vs. Baselines `87.95%–91.96%`), where **`44 / 46` (`95.65%`)** contain relevant evidence in the full extracted text (`30` LLM abstentions on incomplete `top_k=4` chunks, `10` `< 0.08` retrieval gates, `6` `ConfidenceFilter` rejections from `ClaimVerifier` negation false positives).

## 2. Strategy Comparison (`28` Papers: `224` Answerable + `56` Unanswerable)

| Strategy | Fully Answered | Partially Answered | Answerable Abstentions | Empty Answers | Coverage (`ans/224`) | False Abst. (`abst/224`) | Unans. Abst. Recall (`56`) | Raw Halluc. | Delivered Halluc. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Zero-Shot | 120 | 77 | 27 | 11 | 87.95% | 12.05% | 1.79% (1/56) | 23.65% (70/296) | 23.65% (70/296) |
| Basic | 130 | 75 | 19 | 2 | 91.52% | 8.48% | 0.00% (0/56) | 19.80% (59/298) | 19.80% (59/298) |
| Chain-of-Thought | 116 | 90 | 18 | 3 | 91.96% | 8.04% | 3.57% (2/56) | 25.89% (80/309) | 25.89% (80/309) |
| Few-Shot | 119 | 82 | 23 | 11 | 89.73% | 10.27% | 0.00% (0/56) | 20.91% (60/287) | 20.91% (60/287) |
| **Proposed Framework** | **178** | **0** | **46** | **0** | **79.46%** | **20.54%** | **100.00% (56/56)** | **14.50% (49/338)** | **0.00% (0/304)** |

## 3. Metrics Requiring Independent Human Annotation (Not Yet Calculable)
- **Human-grounded `ClaimVerifier` Precision & Recall** across all 4 classes (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`) on these 28 papers.
- **Human-labeled Evidence Retrieval Recall** (requires gold-standard passage annotations rather than keyword heuristics).
- See `human_annotation_protocol.md` for the independent annotation design.
