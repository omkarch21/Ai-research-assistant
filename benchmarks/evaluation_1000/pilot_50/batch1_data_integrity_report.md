# Batch 1 Data Integrity & Reproducibility Report

## 1. Preserved Original Assets Check
Verified via `git status --short`:
- `backend/app/services/benchmarking/dataset.json`: **Unmodified**
- `backend/app/services/benchmarking/benchmark_results.csv`: **Unmodified**
- `backend/app/services/benchmarking/benchmark_results.json`: **Unmodified**
- `docs/phase11_research_validation/`: **Unmodified**
- `docs/phase12_audit/`: **Unmodified**
- Retrieval weights, `ClaimVerifier` thresholds, and `ConfidenceFilter` thresholds: **Unmodified**

## 2. Batch 1 Artifact Consistency & Reproducibility
- `checkpoint_results.json`: `100` records (`20` papers × `5` strategies), all containing raw answers, retrieved evidence (`Proposed`), raw claims, final claims, citation counts, latencies, and token estimates.
- `resume_state.json`: `total_papers = 50`, `completed_papers = 20`, `remaining_papers = 30`, `paused_due_to_quota = false`.
- `gemini_cache.json`: `355` SHA-256 keyed responses matching `355` HTTP `200` events in `gemini_requests.jsonl` (`1` transient `503` retried and resolved).
- **Reproducibility:** All reported strategy metrics (`batch1_metric_reconciliation.csv`) and API statistics (`355` `200`s, `1` `503` retry, `380,372` tokens) were reproduced directly from `checkpoint_results.json` and `gemini_requests.jsonl`.

## 3. Final Audit Decision: **CONDITIONAL PASS**
**Condition before Batch 2:** Fix `eval_1000_pilot.py` so `final_claims` is verified against `fin_ans` (`ConfidenceFilter`'s delivered text) rather than pre-filter `final_rep["claims"]` when `ConfidenceFilter` strips claims, and flag baseline `100.0%` citation precision as abstract-pointer validity only. Do **not** alter `ClaimVerifier` or `ConfidenceFilter` thresholds during the frozen 50-paper pilot.
