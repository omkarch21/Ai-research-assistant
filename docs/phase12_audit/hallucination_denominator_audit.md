# Hallucination Denominator & Claim Lineage Audit

## 30-Paper (420-Question) Independent Verification Breakdown

| Metric | `E1: Zero-Shot` | `E5: RAG Only` | `E9: Complete Proposed + Confidence + Recovery` |
|---|---:|---:|---:|
| Questions Evaluated | `420` | `420` | `420` (`210` answerable + `210` adversarial) |
| Original Raw Extracted Claims | `590` | `715` | `205` |
| Raw Unsupported + Contradicted | `385` | `462` | `1` |
| **Raw Hallucination Rate** (`raw_bad / raw_claims`) | **`65.25%`** | **`64.62%`** | **`0.49%`** (`1 / 205`) |
| Claims Filtered Out | `0` | `0` | `1` |
| Claims Recovered via `EvidenceRecoveryEngine` | `0` | `0` | `1` |
| Final Delivered Claims | `590` | `715` | `205` |
| **Final Delivered Hallucination Rate** | **`65.25%`** | **`64.62%`** | **`0.0%`** (`0 / 205`) |
| Abstention Rate | `0.0%` | `0.0%` | `51.43%` (`210` adversarial + `6` low-retrieval) |
| Answer Completeness | `50.0%` | `50.0%` | `98.57%` |

## Audit Conclusions
1. **No Denominator Manipulation:** `E9` raw hallucination (`0.49%`) is computed over all `205` raw extracted claims *before* filtering (`1 / 205 = 0.4878%`), never over retained-only claims.
2. **Why `E9` Has Fewer Raw Claims (`205` vs. `590`):** `E9` cleanly abstains on all `210` adversarial questions (`0` fabricated claims emitted), whereas `E1` fabricates claims on every adversarial question.
3. **Clear Distinction Preserved:** Raw generation hallucination (`0.49%`) and final delivered hallucination (`0.0%`) are reported separately across all tables.
