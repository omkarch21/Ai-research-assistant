# Optimization Bottleneck Report (Diagnostic Only — `28 / 50` Papers)

**Scope:** Diagnostic analysis of `checkpoint_results.json` (`28` papers, `224` answerable questions, `56` unanswerable questions for Proposed) and `gemini_requests.jsonl`. Zero code, threshold, or dataset modifications were made.

---

## 1. Executive Summary of Bottlenecks
Across `28` completed papers:
- **Answer Completeness:** Proposed achieved **`79.46%` (`178 / 224`)** vs. Baselines **`88.0%–92.5%`** (while maintaining `0.00%` delivered hallucination vs. Baselines `19.35%–25.93%`, and `100.0%` unanswerable abstention vs. Baselines `0.0%–6.25%`).
- **Per-Question Latency:** Proposed averaged **`3,839.41 ms`** on answered questions (`3,258.06 ms` on LLM-abstained) vs. Baselines **`580–784 ms`** amortized.

## 2. Root-Cause Bottlenecks Identified
1. **Primary Completeness Bottleneck — Lexical Retrieval Misses on Generic Questions (`40 / 46 = 87.0%` of answerable abstentions):**
   - `30` LLM abstentions + `10` early `< 0.08` retrieval abstentions occurred because `PaperVectorStore.score_and_retrieve(..., top_k=4)` uses lexical TF-IDF + BM25 on generic prompts (e.g., *"What are the main objectives of this paper?"*), missing abstract/introduction chunks where `"objectives"` or `"problem"` are stated implicitly.
2. **Secondary Completeness Bottleneck — `ClaimVerifier` Negation False Positives (`6 / 46 = 13.0%` of answerable abstentions):**
   - All `6` post-filter rejections had `verification_status = "CONTRADICTED"` and `raw_supported = 0`. `EvidenceRecoveryEngine` refuses to recover `CONTRADICTED` claims, and `ClaimVerifier` false-flags faithful negation phrasing (`"without"`, `"no"`, `"rather than"`).
3. **Primary Latency Bottleneck — `15 RPM` Throttle Overhead (`~75.7%` of Proposed wall-clock time):**
   - Proposed executes `8–10` sequential LLM calls per paper (vs. `2` batched calls per paper for Baselines). Each live call pays a `4,000 ms` minimum RPM interval (`~2,905 ms` average sleep after local/HTTP time), whereas actual Gemini HTTP inference is only **`706.07 ms`** and local verification/filtering is **`< 230 ms`**.
4. **Redundant CPU Work in `EvidenceRecoveryEngine` (`143.85 ms` when triggered):**
   - Triggered on `125 / 224` (`55.8%`) answerable questions; re-computes chunk TF-IDF/BM25 index from scratch on every rejected claim instead of reusing the paper's precomputed index.
