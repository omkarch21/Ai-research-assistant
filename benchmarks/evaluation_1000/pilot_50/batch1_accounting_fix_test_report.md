# Accounting Fix Regression Test Report

**Test Command:** `python -m pytest tests/test_eval_1000_accounting_fix.py tests/test_gemini_quota_and_resume.py -v`  
**Result:** **`9 passed, 0 failed`** (`1.99s`)

| Test | Verification Scope | Status |
|---|---|---|
| `test_rejected_claims_excluded_and_supported_retained` | Excluded rejected claims from delivered counts; retained supported claims | PASSED |
| `test_raw_and_final_hallucination_use_distinct_denominators` | Raw vs. final hallucination numerators & denominators separated | PASSED |
| `test_empty_final_answers_and_abstentions_return_zero_claims` | Empty strings & abstention phrases yield `0` delivered claims | PASSED |
| `test_phase11_12_thresholds_remain_frozen` | `HIGH_SUPPORT=0.65`, `PARTIAL_SUPPORT=0.35`, `MIN_RETRIEVAL=0.08` unchanged | PASSED |
| `test_throttling_enforces_min_interval` | RPM throttling interval enforced | PASSED |
| `test_retries_and_retry_after_on_transient_429` | `Retry-After` & backoff retries | PASSED |
| `test_daily_quota_exhaustion_pauses_cleanly` | `DailyQuotaExhaustedError` safe pause & no key logging | PASSED |
| `test_cache_hits_only_on_identical_config` | Exact-config SHA-256 caching | PASSED |
| `test_resume_manager_tracks_batches_and_pause` | Batch checkpointing & manual resume | PASSED |
