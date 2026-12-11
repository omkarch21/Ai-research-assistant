# Hallucination Validation Audit (Phase 1 & Phase 2)

## Root-Cause Audit of Prior 0.0% Claim
1. **Post-Filtering Denominator Bias:** `ClaimBasedHallucinationEvaluator` previously discarded `UNSUPPORTED` and `CONTRADICTED` claims for `Proposed` *before* computing the denominator, while evaluating all raw claims for baselines.
2. **Self-Judged Verifier Bias:** `ClaimVerifier` acted as both runtime filter and ground-truth evaluator without an independent annotated claim benchmark.
3. **Asymmetric Schema Metric:** `Proposed` used `schema_adherence_pct` while baselines used `field_completeness_pct`.
4. **Token-Level vs. Claim-Level Discrepancy:** `AutomatedScoringEngine` measures token vocabulary novelty (`10.64%` live 7-way), whereas claim-level evaluation measures factual claim support.

## Phase 2 Fix Implemented
- Added `ClaimTracker` (`ClaimTrackingRecord`) preserving `original_answer`, `extracted_claims`, `evidence`, `scores`, `classifications`, `filtered_claims`, and `final_delivered_answer`.
- Separated `raw_hallucination_rate` (pre-filter) from `final_hallucination_rate` (post-filter), and added `abstention_rate` and `answer_completeness`.

## 100-Paper Corpus Re-Audit (Symmetric Evaluation)
| Strategy | Raw Claims | Final Claims | Filtered | Raw Halluc (%) | Final Halluc (%) | Completeness (%) | Abstention (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Zero-Shot | 400 | 400 | 0 | 39.75% | 39.75% | 100.0% | 0.0% |
| Basic | 707 | 707 | 0 | 52.33% | 52.33% | 100.0% | 0.0% |
| Chain-of-Thought | 1407 | 1407 | 0 | 87.28% | 87.28% | 100.0% | 0.0% |
| Few-Shot | 1095 | 1095 | 0 | 73.7% | 73.7% | 100.0% | 0.0% |
| Proposed Reusable Structured Prompting Framework | 2434 | 1294 | 1140 | 46.84% | 0.0% | 53.11% | 0.0% |
