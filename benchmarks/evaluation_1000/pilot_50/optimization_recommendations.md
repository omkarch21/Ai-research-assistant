# Optimization Recommendations (For Separate Experimental Branch Post-Pilot)

**Important:** None of these optimizations are implemented now. Complete the frozen 50-paper pilot (`22` remaining papers) first, then evaluate these on a separate experimental branch.

---

## Recommendation 1 (Highest Completeness Impact): Section-Aware + Query-Expanded Retrieval (`Abstract`/`Intro` Pinning)
- **Current Behavior:** `PaperVectorStore.score_and_retrieve(..., top_k=4)` uses unexpanded lexical TF-IDF + BM25 on raw question strings (e.g., `"What are the main objectives of this paper?"`).
- **Identified Problem:** `40 / 46` (`87.0%`) answerable abstentions occur at retrieval `< 0.08` (`10`) or LLM abstention (`30`), led by `Q2_objectives` (`13`) and `Q1_problem` (`6`) when generic query terms do not match domain phrasing.
- **Proposed Improvement:** Always include the `Abstract` (Page 1) chunk alongside `top_k=5–6` query-expanded chunks (e.g., mapping `Q1_problem`/`Q2_objectives` to `"abstract introduction problem goal propose"` and `Q8_limitations` to `"limitation future work constraint threat"`).
- **Expected Benefit:** Reduce answerable abstentions on `Q1/Q2/Q7/Q8` by `50–70%`, raising completeness from `~79.5%` toward `90%+`.
- **Risk to Hallucination Control:** Low if `ClaimVerifier`, `ConfidenceFilter`, and strict anti-hallucination prompting remain active; must verify `Q9–Q10` unanswerable abstention stays `100%`.
- **Independent Test:** Run on a held-out 10-paper dev split; assert completeness increases without increasing final delivered hallucination (`0%`) or degrading `Q9–Q10` abstention (`100%`).

## Recommendation 2 (Highest Latency & Quota Impact): Batched Multi-Question RAG Generation (`1–2` Calls/Paper)
- **Current Behavior:** Proposed makes `8–10` sequential Gemini calls per paper, paying a `4.0s` `15 RPM` throttle wait on every single question (`~75.7%` of total latency).
- **Identified Problem:** Sequential per-question calls consume `~10` RPD per paper and `~3.8s`/question even though Gemini HTTP inference is only `706 ms`.
- **Proposed Improvement:** Retrieve top chunks per question locally (`~79 ms/q`), deduplicate retrieved chunks per paper, and batch `Q1–Q8` into **1 structured JSON RAG call** (preserving per-question chunk provenance tags `[C1]..[Ck]`), keeping `Q9–Q10` separate or unbatched.
- **Expected Benefit:** **4–5× speedup** (from `~3.8s` to `~0.8–1.0s`/question) and **~70% fewer Gemini API calls** (`~3–4` calls/paper instead of `8–10`), enabling `100+` papers/day on free tier.
- **Risk to Hallucination Control:** Moderate — multi-field JSON generation can slightly increase cross-field bleed (`raw_hallucination`); requires strict per-field `ClaimVerifier` + `ConfidenceFilter` verification afterward.
- **Independent Test:** Compare single-question vs. batched-RAG on `20` dev papers for raw/final hallucination delta, completeness, and wall-clock time.

## Recommendation 3: Fix `ClaimVerifier` Negation/Antonym Heuristic False Positives
- **Current Behavior:** `ClaimVerifier` flags sentences containing `"without"`, `"no"`, or `"rather than"` as `CONTRADICTED` even when the source paper uses synonymous negation (`"with no cameras"` vs. `"without using cameras"`).
- **Identified Problem:** Caused all `6 / 6` post-filter answerable rejections (`Stage 3`) and all `6 / 6` false-positive `CONTRADICTED` flags in Batch 1.
- **Proposed Improvement:** Only trigger negation contradiction when **both** the claim and evidence share the same target predicate/entity AND have **opposite polarity** (one negated, one affirmative) — never when both are negative!
- **Expected Benefit:** Eliminates `100%` of the Stage-3 false-positive rejections (`+2.7%` completeness) while keeping real contradictions caught.
- **Risk to Hallucination Control:** Low if tested against the `120`-claim unseen verifier test set (`precision` & `recall` must not drop).
- **Independent Test:** Run `pytest` on the `300`-dev and `120`-unseen verifier test sets and assert recall `>= 91.67%` and precision `100%`.

## Recommendation 4: Precomputed Per-Paper Inverted/BM25 Index & Retrieval-Aware Recovery Caching
- **Current Behavior:** `PaperVectorStore.score_and_retrieve` and `EvidenceRecoveryEngine.attempt_recovery` recompute chunk tokenization/TF-IDF on every query and every rejected claim (`78.97 ms` + `143.85 ms`).
- **Identified Problem:** `EvidenceRecoveryEngine` runs on `55.8%` (`125/224`) of answerable questions, adding `143.85 ms` each time.
- **Proposed Improvement:** Build the paper's `BM25` + `TF-IDF` index **once** per paper and reuse it across all `10` queries and all recovery attempts; persist `retrieval_cache` across runs alongside `gemini_cache.json`.
- **Expected Benefit:** Cuts local CPU retrieval + recovery time by **~70–80%** (`~220 ms` → `~35 ms`).
- **Risk to Hallucination Control:** Zero (mathematically identical scores and retrieved chunks).
- **Independent Test:** Assert bit-for-bit identical retrieved `chunk_id`s and scores vs. uncached `PaperVectorStore.score_and_retrieve`.
