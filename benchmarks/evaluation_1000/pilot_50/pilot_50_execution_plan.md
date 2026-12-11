# 50-Paper Gemini Benchmark Execution Plan (`benchmarks/evaluation_1000/pilot_50/`)

## 1. Fixed Experimental Configuration
- **Model:** `gemini-3.5-flash-lite` (locked across all 5 strategies; no silent model switching)
- **Free-Tier Limits:** `15 RPM`, `250K TPM`, `500 RPD`
- **Strategies Evaluated (5):**
  1. `Zero-Shot` (`2` Gemini calls/paper: 1 structured extraction + 1 batched unanswerable QA)
  2. `Basic` (`2` Gemini calls/paper)
  3. `Chain-of-Thought` (`2` Gemini calls/paper)
  4. `Few-Shot` (`2` Gemini calls/paper)
  5. `Proposed Reusable Structured Prompting Framework` (`8–10` Gemini calls/paper after RAG retrieval + early abstention gating when `max_rel < 0.08`)
- **Frozen Pipeline Components:** `PaperVectorStore` TF-IDF/BM25 weights, `ClaimVerifier` thresholds, `CitationVerifier`, `EvidenceRecoveryEngine`, and `ConfidenceFilter` thresholds (`HIGH_SUPPORT=0.65`, `PARTIAL_SUPPORT=0.35`, `MIN_RETRIEVAL=0.08`) remain completely unchanged.

## 2. Estimated API Call Budget
- **Per Paper:** `16–18` Gemini requests (`~17` average)
- **50-Paper Pilot Total:** **`800–900` Gemini requests**
- **Batching Plan (within 500 RPD free tier):**
  - **Batch 1 (`25` papers):** `~425` requests (`~28–30 min` at `15 RPM`) — leaves ~75 RPD safety margin.
  - **Batch 2 (`25` papers, after manual resume):** `~425` requests (`~28–30 min` at `15 RPM`).

## 3. Quota, Caching, Logging, and Resume Safeguards
- **RPM Throttling:** `GeminiQuotaManager` enforces `60 / 15 = 4.0s` minimum spacing between live requests.
- **Retry & Backoff:** Transient `429`/`503` honors `Retry-After` headers or exponential backoff (`2s, 4s, 8s`, max `3` retries).
- **Daily Quota Pause:** `DailyQuotaExhaustedError` immediately pauses execution, saves `resume_state.json` + `checkpoint_results.json`, and reports completed vs. remaining papers.
- **Exact-Config Request Cache:** `gemini_cache.json` caches responses keyed by SHA-256 of `(model, temperature, max_tokens, response_mime_type, system_prompt, user_prompt)`.
- **No Fallback Mixing:** Fallback outputs are never mixed into Gemini benchmark records.
- **Request Audit Log:** `gemini_requests.jsonl` records timestamp, model, strategy, paper ID, status code, latency, cache hit, retry count, and estimated tokens (never API keys).

## 4. Resume Commands (After Approval)
```powershell
cd backend
# Run Batch 1 (first 25 papers):
python -m app.services.benchmarking.eval_1000_pilot --rpm 15 --max-papers 25
# Resume Batch 2 (remaining 25 papers once quota resets):
python -m app.services.benchmarking.eval_1000_pilot --rpm 15 --max-papers 25
```
