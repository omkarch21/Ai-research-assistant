# Research Gap and Contributions

## A. Defensible Research Gap
Prior literature establishes RAG [5], structured prompting, atomic claim verification [8], [9], post-hoc attribution [11], and selective abstention [12] largely in isolation. Three practical gaps remain in deployed scientific literature assistants:
1. **Unconstrained Generation Before Verification:** RAG alone (`E5`) still produces high raw hallucination rates (**64.62%** in our 30-paper evaluation) when prompts do not constrain claims to retrieved evidence or permit explicit abstention.
2. **Post-Filter Denominator Masking:** Evaluating hallucination only *after* discarding unverified claims hides raw model unreliability and obscures completeness loss (e.g., dropping completeness to **53.11%** in our initial 100-paper heuristic audit).
3. **Lack of Closed-Loop Recovery:** Naive filtering deletes partially grounded claims without attempting to re-search the full paper for supporting evidence, unnecessarily reducing answer completeness.

## B. Research Contributions
Grounded directly in our implemented system and audited Phase 11–12 evidence, this work makes four concrete contributions:
1. **Hybrid TF-IDF and BM25 Evidence Retrieval (`PaperVectorStore`):** A paper-scoped (`paper_id`-isolated) hybrid retriever combining normalized TF-IDF cosine similarity (`0.55`), Okapi BM25 (`0.45`), suffix stemming, and section-title alignment (`+0.12`).
2. **Evidence-Constrained Atomic Claim Generation (`BaseStructuredPrompt` + `EvidenceConstrainedGenerator`):** Reusable Pydantic-validated prompting classes (`v2.1.0`) paired with atomic claim synthesis that tracks `ClaimTrackingRecord` lineage and abstains rather than emitting filler.
3. **Structured Claim-Level Verification (`ClaimVerifier` + `CitationVerifier`):** Deterministic decomposition and 4-class verification (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`) incorporating stemming, metric-vs-integer numeric separation, entity-gated contradiction checks, and antonym/contrast cues—achieving **96.15%** precision / **100.0%** recall on 300 dev claims and **100.0%** precision / **91.67%** recall on 120 unseen test claims.
4. **Evidence-Based Claim Recovery and Abstention (`EvidenceRecoveryEngine` + `ConfidenceFilter`):** A closed-loop recovery stage that re-queries full-paper chunks for rejected/partial non-contradicted claims, re-verifies before retention, and enforces calibrated deterministic abstention—achieving **0.49%** raw and **0.0%** final delivered claim-level hallucination with **98.57%** answer completeness on 420 held-out questions.
