# Final Pre-Execution Audit — Quota-Aware 50-Paper Gemini Benchmark

**Audit Date:** 2026-12-11  
**Target Directory:** `benchmarks/evaluation_1000/pilot_50/`  
**Execution Status:** Not started (awaiting explicit approval after quota reset)

---

## 1. Actual API Request Estimate for 25 Papers (All 5 Strategies, Cache, Retries)

- **Per Paper (Cold Cache, 0 Retries):**
  - `Zero-Shot`: `2` requests (`1` 17-field JSON extraction + `1` batched 2-question unanswerable QA)
  - `Basic`: `2` requests
  - `Chain-of-Thought`: `2` requests
  - `Few-Shot`: `2` requests
  - `Proposed Reusable Structured Prompting Framework`: `8–10` requests (`8` answerable RAG-grounded QA calls + `0–2` unanswerable calls; early abstention skips the LLM call whenever `max_rel < 0.08`)
  - **Subtotal per paper:** `16–18` Gemini API requests (`18` worst-case).
- **Cache Hits on First-Time 25-Paper Run:** **`0` expected cache hits** (all 25 papers have distinct `arxiv_id`, titles, abstracts, and retrieved chunks). Cache hits only occur on resume/re-run of identical requests.
- **25-Paper Total Request Estimate:**
  - **Nominal (0% retries):** `400–450` requests (`25 × 16` to `25 × 18`).
  - **With 10–15% transient retry overhead (`429`/`503`):** **`460–518` requests** (worst-case retry burst with `max_retries=3` can exceed `500`).

## 2. Fit Within 500 RPD Free-Tier Quota & Batch Size Recommendation

- **Verdict for 25 Papers:** **Tight / Risky.** At `18` worst-case calls/paper (`450` nominal), even a `12%` transient retry rate (`~54` retries) pushes a 25-paper batch to **`504` requests**, exceeding the **`500 RPD`** free-tier limit of `gemini-3.5-flash-lite`.
- **Recommended Safe Batch Size:** **`20` papers per batch** (`--max-papers 20`):
  - Nominal worst-case: `20 × 18 = 360` requests.
  - Safety headroom for retries/transient `429`s: **`140` requests (`28%` margin)** below `500 RPD`.
  - Full 50-paper schedule: **Batch 1 (`20` papers) → Batch 2 (`20` papers) → Batch 3 (`10` papers)**.

## 3. Quota Manager Handling (Success, Transient Failures, Daily Quota, Manual Resume)

- **Verified in `gemini_quota_manager.py` & `benchmark_resume_manager.py` (5/5 unit tests passed):**
  - **Successful requests (`200`):** Enforces `60 / rpm_limit` spacing (`4.0s` at `15 RPM`), parses candidate text, saves to `gemini_cache.json`, and logs to `gemini_requests.jsonl`.
  - **Transient failures (`429`/`503`):** Honors numeric `Retry-After` headers (capped at `120s`) or exponential backoff (`2s, 4s, 8s`) up to `max_retries=3`.
  - **Daily quota exhaustion:** `_is_daily_quota_error` detects free-tier/daily quota messages on HTTP `429`, increments `daily_quota_pauses`, and raises `DailyQuotaExhaustedError`. `run_pilot_50` catches it, calls `resume_mgr.mark_paused(...)`, writes `resume_state.json`, and exits without fabricating or falling back.
  - **Manual resume:** `BenchmarkResumeManager` does not auto-schedule or assume reset times; `clear_pause()` is only triggered on explicit manual re-execution.

## 4. Exact-Configuration Request Caching

- **Verified (`GeminiQuotaManager.build_cache_key`):**
  - SHA-256 hashes `(model, temperature, max_tokens, response_mime_type, system_prompt, user_prompt)` with `sort_keys=True`.
  - Verified by `test_cache_hits_only_on_identical_config`: identical `(prompt, temperature=0.2)` hits cache (`cache_hits == 1`), while changing `temperature=0.5` triggers a fresh API call.

## 5. Checkpoint Recovery & Duplicate Prevention

- **Verified (`BenchmarkResumeManager`):**
  - Completed papers are persisted immediately after all 5 strategies finish (`record_paper_results(pid, paper_records)` into `checkpoint_results.json` and `resume_state.json`).
  - A paper is marked complete only when all `5` strategies are present (`cnt >= 5`), preventing partial-paper duplicates.
  - `run_pilot_50` skips any `pid` where `resume_mgr.is_completed(pid)` is `True`.

## 6. Model & Generation Configuration Consistency Across All 5 Strategies

- **Same Gemini Model:** **Verified.** All 5 strategies call the exact same `quota_mgr` pinned to `settings.OPENAI_MODEL` (`gemini-3.5-flash-lite`), with **no** fallback model loop (unlike `AIService._call_vertex_express_api`).
- **Generation Parameters Observed in `eval_1000_pilot.py`:**
  - Baselines (structured 17-field JSON): `temperature=0.2`, `max_tokens=1200`, `response_mime_type="application/json"`.
  - Baselines (batched unanswerable JSON): `temperature=0.3`, `max_tokens=300`, `response_mime_type="application/json"`.
  - Proposed (RAG QA): `temperature=0.2`, `max_tokens=300`, `response_mime_type="text/plain"`.
  - *Note:* Differences are strictly output-format/length bounds (`JSON` schema vs `1–3` sentence QA); the model is identical across all 5 strategies.

## 7. Preservation of Raw Responses & Intermediate Evidence

- **Verified:**
  - `gemini_cache.json` preserves raw model string outputs per request hash.
  - `benchmark_results.json` preserves per-question `raw_answer`, `final_answer`, `abstained`, `verification_status`, `evidence_support_score`, `retrieved_evidence` (`section`, `page`, `score`, `excerpt`), `raw_claims`, `final_claims`, citation counts, latency, and token estimates.

## 8. Isolation of Fallback Results

- **Verified:**
  - `eval_1000_pilot.py` routes all 5 strategies exclusively through `GeminiQuotaManager.generate(...)` and never calls `generate_heuristic_ai_analysis` or `EvidenceConstrainedGenerator` as a silent fallback.
  - Stale `checkpoint_results.json` from the earlier aborted run was removed; `benchmarks/evaluation_1000/pilot_50/` currently contains only `api_usage_audit.md`, `evaluation_questions.json`, `pilot_50_execution_plan.md`, and `selected_papers.csv`.
  - All preserved artifacts (`dataset.json`, `benchmark_results.csv`, `benchmark_results.json`, Phase 11/12 reports, retrieval weights, `ClaimVerifier`/`ConfidenceFilter` thresholds) remain untouched (`git status --short` clean).
