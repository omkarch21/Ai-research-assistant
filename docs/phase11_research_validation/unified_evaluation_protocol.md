# Unified Evaluation Protocol (Phase 11.2)

## Reconciliation of Prior 100-Paper vs. 80-Question Results
- The prior 100-paper audit (`46.84%` raw hallucination, `53.11%` completeness) ran `generate_heuristic_ai_analysis` (`use_offline_deterministic=True`), which emitted ungrounded template boilerplate across 17 schema fields.
- The prior 80-question evaluation (`2.78%` raw hallucination, `98.75%` completeness) evaluated targeted QA over 10 held-out papers.

## Unified Claim-Level Denominator Definitions
- **Raw Hallucination Rate:** `(raw_unsupported + raw_contradicted) / max(1, raw_total_claims) * 100` (never computed over retained-only claims).
- **Final Delivered Hallucination Rate:** `(final_unsupported + final_contradicted) / final_claims * 100` (or `0.0%` when cleanly abstained).
- **Factual Accuracy:** `final_supported / final_claims * 100`.
- **Citation Precision:** `valid_citations / total_delivered_citations * 100`.
- **Answer Completeness:** `%` of questions either answered with `>=1` verified supported claim (for answerable queries) or cleanly abstained (for adversarial/missing-info queries).
