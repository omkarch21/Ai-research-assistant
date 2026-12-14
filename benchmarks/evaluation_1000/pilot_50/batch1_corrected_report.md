# Corrected Batch 1 Execution Report (`20 / 50` Papers, Zero New API Calls)

**Model:** `gemini-3.5-flash-lite` (`RPM = 15`) | **Original Report:** `batch1_report.md` (preserved unchanged)  
**Correction Applied:** Recalculated `final_claims` strictly from `ConfidenceFilter`'s delivered `final_answer` via `extract_delivered_claims` (recomputing offline from saved `checkpoint_results.json` without any new API calls).

## 1. Accounting Correction & Denominator Change
- **Previous (`batch1_report.md`):** Logged `final_rep["claims"]` before `ConfidenceFilter` stripped rejected claims from `final_answer`, yielding **`6 / 225` (`2.67%`)** final hallucination for Proposed.
- **Corrected (`batch1_corrected_metrics.csv`):** Counts only claims actually delivered in `final_answer`, excluding the `6` claims already stripped by `ConfidenceFilter`: **`0 / 219` (`0.00%`)** final delivered hallucination, while preserving raw pre-filter hallucination at **`37 / 242` (`15.29%`)**.

## 2. Corrected Strategy Metrics (`20` Papers × `10` Questions = `200` Questions/Strategy)

| Strategy | Raw Halluc. % (bad/raw) | Final Halluc. % (bad/final) | Completeness % (ans/160) | Unans. Abstention % (abst/40) | Citation Prec. % (val/tot) |
|---|---:|---:|---:|---:|---:|
| Zero-Shot | 23.88% (48/201) | 23.88% (48/201) | 86.25% (138/160) | 2.50% (1/40) | 100.0% (177/177)* |
| Basic | 20.00% (41/205) | 20.00% (41/205) | 92.50% (148/160) | 0.00% (0/40) | 100.0% (188/188)* |
| Chain-of-Thought | 25.93% (56/216) | 25.93% (56/216) | 91.88% (147/160) | 2.50% (1/40) | 100.0% (186/186)* |
| Few-Shot | 20.41% (40/196) | 20.41% (40/196) | 88.12% (141/160) | 0.00% (0/40) | 100.0% (181/181)* |
| **Proposed Framework** | **15.29% (37/242)** | **0.00% (0/219)** | **81.88% (131/160)** | **100.00% (40/40)** | **100.0% (274/274)** |

*\*Baseline citation precision reflects abstract-pointer validity (`section="Abstract", page=1`), not claim-level support.*
