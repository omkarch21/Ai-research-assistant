# Evidence Availability Analysis (`46` Unanswered Answerable Questions)

## 1. Full-Text Evidence Check (`dataset/evaluation_1000/extracted_text/`)
Scanning the full extracted text of each paper for domain/section keywords corresponding to `Q1–Q8` across all `46` abstained answerable questions yielded:
- **Evidence Keywords Present in Full Text:** **`44 / 46` (`95.65%`)**
- **No Keyword Match (`no_keyword_match`):** **`2 / 46` (`4.35%`)** (papers where the target concept, such as explicit limitations, may be absent or phrased non-lexically)

## 2. Failure Taxonomy (`46` Cases)

| Failure Category | Count | % of 46 | Retriever Found Evidence? | Root Cause |
|---|---:|---:|---|---|
| **`A_RETRIEVAL_GATED_BELOW_0.08`** | `10` | `21.7%` | No (`max_rel < 0.08`) | Lexical mismatch between generic query & paper vocabulary |
| **`B_RETRIEVER_MISSED_EVIDENCE_LLM_ABSTAINED`** | `30` | `65.2%` | Partial/Off-target (`top_k=4`) | Relevant section (often Abstract/Intro) ranked outside `top_k=4` |
| **`C_VERIFIER_FALSE_POSITIVE_CONFIDENCE_REJECTED`** | `6` | `13.0%` | Yes (`max_rel >= 0.08`) | `ClaimVerifier` negation heuristic flagged faithful claim as `CONTRADICTED` (`raw_supported=0`), triggering `ConfidenceFilter` rejection |

**Key Takeaway:** `87.0%` (`40/46`) of answerable abstentions are **retrieval coverage failures**, not `ConfidenceFilter` over-filtering.
