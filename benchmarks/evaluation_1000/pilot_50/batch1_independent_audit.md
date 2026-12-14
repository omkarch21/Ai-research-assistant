# Batch 1 Independent Post-Experiment Audit (`20 / 50` Papers)

**Audit Scope:** `batch1_report.md`, `checkpoint_results.json`, `resume_state.json`, `gemini_requests.jsonl`, `gemini_cache.json`  
**Model:** `gemini-3.5-flash-lite` (`RPM = 15`) | **Batch 2/3 Status:** Not started  
**Audit Decision:** **CONDITIONAL PASS** (safe to proceed to Batch 2 after correcting `final_claims` post-filter accounting in `eval_1000_pilot.py`, without modifying frozen retrieval weights or `ClaimVerifier`/`ConfidenceFilter` thresholds)

---

## 1. Dataset, Paper, & Question Verification
- **Papers Verified:** `20` unique `paper_id`s (`100` strategy-paper records in `checkpoint_results.json` = `20 × 5` strategies).
- **Questions Verified:** `200` questions per strategy (`160` answerable `Q1–Q8` + `40` unanswerable `Q9–Q10`), `1,000` total question evaluations.
- **Domain Coverage in Batch 1:** Machine Learning (`8`), Artificial Intelligence (`8`), Data Science (`4`).
- **Resume State:** `resume_state.json` confirms `completed_papers = 20`, `remaining_papers = 30`, `paused_due_to_quota = false`.

## 2. Independent Metric Reconciliation
All strategy metrics in `batch1_report.md` match raw `checkpoint_results.json` recalculations (see `batch1_metric_reconciliation.csv` for exact numerators/denominators):
- **Proposed Framework Raw Hallucination:** `37 / 242 = 15.29%` (`15` `UNSUPPORTED` + `22` `CONTRADICTED`).
- **Proposed Framework Final Hallucination:** `6 / 225 = 2.67%` (all `6` are `CONTRADICTED`; `0` `UNSUPPORTED`, `0` `PARTIALLY_SUPPORTED`, `219` `SUPPORTED`).
- **Proposed Unanswerable Abstention:** **`40 / 40 = 100.0%`**, verified to correspond 100% to `Q9_unans_dataset` (`20/20`) and `Q10_unans_unrelated` (`20/20`).
- **Proposed Answerable Completeness:** `131 / 160 = 81.88%` (`29` answerable abstentions: `5` early retrieval `< 0.08`, `18` LLM abstentions, `6` `ConfidenceFilter` post-verification rejections).

## 3. Critical Methodological & Accounting Findings
1. **Why `15.29%` Raw → `2.67%` Final:**
   - `6` answerable questions were rejected completely by `ConfidenceFilter` (`final_claims = 0`).
   - `EvidenceRecoveryEngine` searched full-paper chunks for `107` `PARTIALLY_SUPPORTED` and `15` `UNSUPPORTED` raw claims, recovering/upgrading `+121` claims to `SUPPORTED` (`98` raw → `219` final `SUPPORTED`).
2. **Audit of the 6 Remaining `CONTRADICTED` Claims (see `batch1_claim_error_analysis.md`):**
   - Direct inspection against `dataset/evaluation_1000/extracted_text/` proved **all `6 / 6` are `ClaimVerifier` negation/antonym false positives** (e.g., `"no cameras"` vs `"without using cameras"`, `"without auxiliary halting heads"`, `"rather than"`), **not** Gemini hallucinations!
   - Furthermore, `eval_1000_pilot.py` logged `final_claims = final_rep.get("claims", [])` even when `ConfidenceFilter` stripped `CONTRADICTED` claims out of `final_answer` (`filtered_answer`), causing `batch1_report.md` to report `6/225 = 2.67%` instead of the actual delivered-text count.
3. **Misleading Baseline Citation Precision (`100.0%`):**
   - Baselines (`Zero-Shot`, `Basic`, `CoT`, `Few-Shot`) hardcode a single abstract citation (`section="Abstract", page=1, excerpt=abstract[:120]`), which passes `CitationVerifier` existence/page/excerpt checks even when the baseline's claims are fabricated (`20.0%–25.93%` hallucination). Baseline `100.0%` citation precision must be flagged as **structural abstract-pointer validity, not claim-level citation support**.
4. **Automated vs. Human-Annotated Metrics:**
   - `raw_hallucination_rate_pct`, `final_hallucination_rate_pct`, `answer_completeness_pct`, `abstention_accuracy_pct`, and `citation_precision_pct` are automated pipeline metrics.
   - True 4-class `ClaimVerifier` precision/recall on answerable questions **cannot** be computed without independent human-annotated claim labels and is marked as requiring human annotation.

## 4. API Accounting & Reproducibility
- `gemini_requests.jsonl`: `356` HTTP events (`355` `200`, `1` `503`), `1` retry, `0` cache hits, `294,508` input + `85,864` output = **`380,372` tokens** (exact match to `batch1_report.md`).
- `gemini_cache.json`: `355` cached entries (1:1 match with `355` HTTP `200` responses).
- Minor rounding note: summing per-strategy rounded per-question token fields in `checkpoint_results.json` gives `380,428` (`+56` tokens vs. `380,372` in `gemini_requests.jsonl` due to integer rounding of `in_toks/10` across `80` baseline paper records).
