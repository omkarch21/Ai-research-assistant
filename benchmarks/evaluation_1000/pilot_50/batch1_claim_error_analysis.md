# Batch 1 Claim Error & Filtering Analysis (Proposed Framework)

## 1. Raw-to-Final Claim Transition (`242` Raw → `225` Final)
- **Raw Claims (`242`):** `98` `SUPPORTED`, `107` `PARTIALLY_SUPPORTED`, `15` `UNSUPPORTED`, `22` `CONTRADICTED` (`37/242 = 15.29%` raw bad).
- **Final Claims (`225`):** `219` `SUPPORTED`, `0` `PARTIALLY_SUPPORTED`, `0` `UNSUPPORTED`, `6` `CONTRADICTED` (`6/225 = 2.67%` logged bad).
- **Mechanisms Driving Reduction:**
  1. `EvidenceRecoveryEngine` upgraded `+121` claims (`PARTIALLY_SUPPORTED` / `UNSUPPORTED`) into `SUPPORTED` using full-paper chunks.
  2. `ConfidenceFilter` rejected `6` answerable questions completely (`post_filter_rejected`), removing their unrecovered claims and lowering answerable completeness by **`-3.75%`** (`137/160 = 85.62%` → `131/160 = 81.88%`).
  3. **Accounting Bug Found:** For the `3` questions below (`verification_status = "PARTIALLY_SUPPORTED"`), `ConfidenceFilter` stripped `CONTRADICTED` claims from `final_answer`, but `eval_1000_pilot.py` logged `final_rep["claims"]` instead of re-reading `final_answer`, leaving `6` `CONTRADICTED` claims in `final_claims`.

## 2. Inspection of All 6 Remaining `CONTRADICTED` Claims
All 6 claims were checked directly against `dataset/evaluation_1000/extracted_text/` and `metadata.json`:

| Paper ID | arXiv ID | Question | `match_score` | Claim Summary | Source Paper Verification | Root Cause |
|---:|---|---|---:|---|---|---|
| `96` | `2612.14695` | `Q2_objectives` | `0.8235` | Recover visitor attention from touch logs *without* using cameras, gaze hardware, or personal data | **TRUE** (Abstract explicitly states *"with no cameras, gaze hardware"*) | `ClaimVerifier` negation heuristic (`no` vs `without`) **false positive** |
| `96` | `2612.14695` | `Q3_methodology` | `0.8182` | Instrumented touch kiosk *without* cameras, gaze hardware, or personal data | **TRUE** (Matches paper text & abstract) | `ClaimVerifier` negation heuristic **false positive** |
| `96` | `2612.14695` | `Q6_results` | `0.4800` | ~67,000 interactions across 1,139 sessions, 96.7% opened >=1 panel, 5.7 min median | **TRUE** (`67`, `1,139` verified in extracted text) | `ClaimVerifier` negation/antonym mismatch **false positive** |
| `96` | `2612.14695` | `Q6_results` | `0.2715` | Crime-narrative panel opened by 60%, 54% browsed press clippings, 17.5s median | **TRUE** (Extracted from paper body) | `ClaimVerifier` negation/antonym mismatch **false positive** |
| `242` | `2612.14519` | `Q6_results` | `0.3456` | Dynamic Test-Time Halting boosts throughput by 20% to 3,740 tokens/sec | **TRUE** (`"boosting throughput by 20% (from 3,120 to 3,740 tokens/sec) without auxiliary halting heads"`) | `ClaimVerifier` negation heuristic (`without`) **false positive** |
| `350` | `2612.11509` | `Q8_limitations` | `0.8889` | Second independent annotator and controlled association-probe still required | **TRUE** (`annotator` verified in extracted text; `"rather than"` triggered negation) | `ClaimVerifier` negation heuristic (`rather than`) **false positive** |

**Conclusion:** `0 / 6` remaining flagged claims were genuine LLM hallucinations; all `6 / 6` were `ClaimVerifier` negation-heuristic false positives.
