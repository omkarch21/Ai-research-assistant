# Independent Human Annotation Protocol (Representative Sample)

**Purpose:** Establish ground-truth metrics that cannot be computed automatically (`ClaimVerifier` 4-class precision/recall, true answerability, and evidence retrieval recall) without using `ClaimVerifier` as its own judge.

## 1. Sampling Design
- **Sample Size:** `10` papers stratified across all `7` CS subdomains (`2` AI, `2` ML, `2` DS, `1` SE, `1` CS, `1` CC, `1` Gen CS) × `10` questions = **`100` question instances** (`80` answerable + `20` unanswerable), yielding `~120–150` atomic claims.
- **Annotators:** `2` independent CS researchers blind to strategy identity and `ClaimVerifier` outputs; disagreements adjudicated by a `3rd` senior reviewer. Inter-annotator agreement reported via **Cohen's $\kappa$**.

## 2. Independent Annotation Schema (Per Question & Claim)
1. **Question Answerability:** `ANSWERABLE` | `PARTIALLY_ANSWERABLE` | `UNANSWERABLE` (verified against full PDF).
2. **Evidence Availability & Gold Passage:** Page number(s) and verbatim excerpt(s) in the PDF supporting the answer (enables **Evidence Retrieval Recall@4**).
3. **Claim-Level Support (per atomic claim):** `SUPPORTED` | `PARTIALLY_SUPPORTED` | `UNSUPPORTED` | `CONTRADICTED` (enables **Human-Grounded `ClaimVerifier` Precision, Recall, F1**).
4. **Answer Completeness:** `COMPLETE` | `PARTIAL` | `MISSING`.
5. **Abstention Justification:** `JUSTIFIED` (evidence absent/insufficient) | `FALSE_ABSTENTION` (gold evidence exists in paper).
