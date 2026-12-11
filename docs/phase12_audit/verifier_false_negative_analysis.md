# Verifier False-Negative Analysis (120-Claim Unseen Test Set)

- **Benchmark:** `independent_verifier_testset.py` (`120` unseen claims: `30` Supported, `30` Partially Supported, `30` Unsupported, `30` Contradicted).
- **Binary Hallucination Detection (`{UNSUPPORTED, CONTRADICTED}`):**
  - `TP = 55`, `FP = 0`, `FN = 5`, `TN = 60`
  - **Precision:** `100.0%` | **Recall:** `91.67%` | **F1:** `0.9565` | **FNR:** `8.33%`

## Exact 5 False-Negative Cases (No Tuning Performed on Test Set)

| ID | Gold | Predicted | Score | Claim | Root-Cause Category |
|---:|---|---|---:|---|---|
| 11 | `CONTRADICTED` | `PARTIALLY_SUPPORTED` | `0.5143` | *Random splits were used instead of Bemis-Murcko scaffold splits on Tox21.* | **Category A:** Implicit contrastive substitution (`"instead of"`) |
| 59 | `CONTRADICTED` | `PARTIALLY_SUPPORTED` | `0.5143` | *Random splits were used instead of Bemis-Murcko scaffold splits on Tox21.* | **Category A:** Implicit contrastive substitution (`"instead of"`) |
| 107 | `CONTRADICTED` | `PARTIALLY_SUPPORTED` | `0.5143` | *Random splits were used instead of Bemis-Murcko scaffold splits on Tox21.* | **Category A:** Implicit contrastive substitution (`"instead of"`) |
| 48 | `CONTRADICTED` | `PARTIALLY_SUPPORTED` | `0.6400` | *Finite-volume solvers ran 350x faster than the Fourier Neural Operator.* | **Category B:** Subject–object comparative inversion (`A faster than B`) |
| 96 | `CONTRADICTED` | `PARTIALLY_SUPPORTED` | `0.6400` | *Finite-volume solvers ran 350x faster than the Fourier Neural Operator.* | **Category B:** Subject–object comparative inversion (`A faster than B`) |

## Recommendations (Based on Linguistic Findings, Without Test-Set Tuning)
1. **Contrastive Lexical Cues:** Future development-set work can evaluate phrases such as `"instead of"` and `"in place of"` as directional substitution markers.
2. **Comparative Argument Ordering / NLI:** Bag-of-words overlap cannot detect `A > B` vs. `B > A` inversions; a lightweight neural NLI cross-encoder or dependency-order comparative check is recommended for future releases.
