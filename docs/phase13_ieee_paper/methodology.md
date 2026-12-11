# Proposed Methodology

## A. Document Ingestion, Preprocessing, and Chunking
Uploaded PDFs are processed via `pdfplumber`, `pypdf`, and `PyMuPDF` into structured sections (`Abstract`, `Methodology`, `Dataset`, `Results`, `Limitations`, `Conclusion`) with page metadata; when section headers use non-standard layouts (e.g., IEEE Roman numerals), `ContextRetriever` falls back to page-by-page extraction excluding trailing `REFERENCES`. `PaperChunker` segments text into sentence-aware overlapping chunks (`max_chars = 500`, 1-sentence boundary overlap) tagged with `(paper_id, section, page)`.

## B. Hybrid Retrieval Scoring (`PaperVectorStore`)
All queries are strictly scoped to `target_paper_id` to prevent cross-document contamination. After suffix stemming (`_stem`), let $q$ be the query token set, $d$ a chunk token list of length $|d|$, $\bar{l}$ the mean chunk length, and $N$ the number of chunks in the paper. We compute:
1. **TF-IDF Cosine Similarity:**
   $$\text{sim}_{\text{tfidf}}(q, d) = \frac{\sum_{t \in q \cap d} w_{t,q} \cdot w_{t,d}}{\|w_q\|_2 \, \|w_d\|_2}, \quad w_{t,x} = \frac{\text{tf}_{t,x}}{|x|} \left(\ln\frac{N+1}{\text{df}_t+1} + 1\right)$$
2. **Normalized BM25 Score ($k_1 = 1.5, b = 0.75$):**
   $$\text{BM25}_{\text{norm}}(q, d) = \min\!\left(1.0,\; \frac{\sum_{t \in q} \text{idf}_t \cdot \frac{f_{t,d}(k_1+1)}{f_{t,d} + k_1(1 - b + b\frac{|d|}{\bar{l}})}}{\max(1.0,\; 2.5\,|q|)}\right)$$
3. **Hybrid Section-Aware Score:**
   $$S(q, d) = \min\!\left(1.0,\; 0.55\,\text{sim}_{\text{tfidf}}(q, d) + 0.45\,\text{BM25}_{\text{norm}}(q, d) + 0.12\,|q \cap \text{sec}(d)|\right)$$

## C. Evidence-Constrained Generation & Structured Prompting
`PromptManager` orchestrates 9 versioned (`v2.1.0`) `BaseStructuredPrompt` subclasses with strict Pydantic input/output schemas and `ANTI_HALLUCINATION_SYSTEM_RULES`. `EvidenceConstrainedGenerator` extracts atomic claims (`AtomicClaimRecord`) strictly from chunks with $S(q, d) \ge 0.08$, returning `UNAVAILABLE_INFO_RESPONSE` when evidence is absent.

## D. Claim-Level Verification (`ClaimVerifier`) & Citation Validation (`CitationVerifier`)
Each extracted claim $c$ is compared against retrieved chunks. Let $T(c)$ be stemmed content tokens, $s^*$ the highest-overlap sentence in chunk $d$, and $\text{ov}(c, d) = |T(c) \cap T(d)| / |T(c)|$. Entity and numeric penalties ($\times 0.72$ each) yield $\text{score}(c, d)$. Contradiction triggers if: (i) `entity_ok` holds and metric/integer numbers conflict with $s^*$, or (ii) negation/contrast polarity differs (`not`, `without`, `rather`, antonym pairs). Classification rules:
- `CONTRADICTED` if contradiction detected;
- `SUPPORTED` if $\text{score} \ge 0.65$;
- `PARTIALLY_SUPPORTED` if $\text{score} \ge 0.28$ or ($\text{ov} \ge 0.30$ and $|T(c) \cap T(d)| \ge 2$);
- `UNSUPPORTED` otherwise.
`CitationVerifier` validates document existence, `1 <= page <= page_count`, and chunk-level lexical grounding.

## E. Evidence-Based Claim Recovery (`EvidenceRecoveryEngine`)
For non-contradicted rejected/partial claims, `EvidenceRecoveryEngine` re-queries all paper chunks (`top_k = 3`, $\text{min\_score} = 0.08$). If the claim is verified (`SUPPORTED`) against expanded chunks, it is retained; otherwise, a grounded claim is regenerated from the top retrieved sentence and re-verified, retaining it only if `SUPPORTED`.

## F. Confidence Filtering, Abstention, and Lineage Tracking
`ConfidenceFilter` computes deterministic support:
$$\text{SupportScore} = \min\!\left(1.0,\; 0.35\min(1.0, 1.5\,r_{\max}) + 0.45\,\text{cov} + 0.20\,\text{cit\_rate}\right)$$
Abstention (`ABSTENTION_FALLBACK_RESPONSE`) triggers if $r_{\max} < 0.08$, $\text{contradicted} > 0 \land \text{supported} = 0$, or $\text{SupportScore} < 0.35$. `ClaimTracker` records all raw, filtered, recovered, and final delivered claims without altering raw denominators.
