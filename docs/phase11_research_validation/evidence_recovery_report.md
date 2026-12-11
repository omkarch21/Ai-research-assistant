# Evidence-Based Claim Recovery Report (Phase 11.5)

`EvidenceRecoveryEngine.attempt_recovery()` searches full-paper chunks when a non-contradicted claim fails initial verification, regenerates strictly from retrieved evidence, and re-verifies before retention.

- **30-Paper E9 Held-Out:** `recovered_claims = 1`, `filtered_claims = 1`, `final_hallucination_rate = 0.0%`.
- **100-Paper Corpus Check:** `original_factual_claims = 598`, `correctly_retained_claims = 598`, `recovered_claims = 0`, `final_factual_completeness = 100.0%`.
