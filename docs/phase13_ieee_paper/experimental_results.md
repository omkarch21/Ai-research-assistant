# Experimental Results and Discussion

## A. 30-Paper / 420-Question Held-Out Evaluation (`E1`–`E9` Ablation)
Across 30 independent papers (zero title overlap with `dataset.json`) and 420 questions (210 answerable + 210 adversarial across 7 categories), the complete pipeline (`E9`) achieved:
- **Raw Pre-Filter Hallucination Rate:** **`0.49%`** (`1 / 205` raw claims; down from `65.25%` in `E1` Zero-Shot and `64.62%` in `E5` RAG Only).
- **Final Delivered Hallucination Rate:** **`0.0%`** (`0 / 205`, with `1` ungrounded claim filtered and `1` recovered via `EvidenceRecoveryEngine`).
- **Factual Accuracy, Citation Precision & Schema Adherence:** **`100.0%`**, **`100.0%`**, and **`100.0%`**.
- **Answer Completeness & Abstention Rate:** **`98.57%`** completeness with a **`51.43%`** abstention rate. Crucially, the `51.43%` abstention rate is **expected and desirable** because exactly `50.0%` (`210 / 420`) of the evaluation queries are adversarial unanswerable/false-premise questions (`100.0%` adversarial abstention accuracy), plus `1.43%` (`6 / 420`) low-retrieval answerable queries.

## B. Verifier Performance & Explanation of `91.67%` Unseen Recall
- **300-Claim Development Benchmark:** Binary hallucination detection Precision = **`96.15%`**, Recall = **`100.0%`**, F1 = **`0.9804`**, 4-Class Accuracy = **`93.33%`** (up from `73.53%` precision / `76.67%` accuracy baseline).
- **120-Claim Unseen Test Set (Zero Tuning Performed):** Precision = **`100.0%`** (`FP = 0`), Recall = **`91.67%`** (`55 / 60`), F1 = **`0.9565`**, 4-Class Accuracy = **`90.0%`**.
- **False-Negative Analysis:** All `5` false negatives were `CONTRADICTED` claims misclassified as `PARTIALLY_SUPPORTED` due to (a) `3` implicit `"instead of"` lexical substitutions (IDs `11`, `59`, `107`, score `0.5143`), and (b) `2` subject–object comparative inversions (`"Finite-volume solvers ran 350x faster than the Fourier Neural Operator"`, IDs `48`, `96`, score `0.6400`), which bag-of-words overlap cannot distinguish without NLI or syntactic argument ordering.

## C. Clustered Statistical Analysis (`N = 30` Papers, `df = 29`)
To avoid treating clustered questions from the same paper as independent observations, metrics were aggregated to paper-level means (`N = 30`, `t_crit = 2.045`):
- **`E9` vs. `E1` (Zero-Shot):** `mean diff = -65.207%`, `SD = 2.165`, `95% CI = [-66.015, -64.398]`, `t = -165.0`, `p = 1e-12`, Cohen's `dz = -30.125`.
- **`E9` vs. `E5` (RAG Only):** `mean diff = -63.795%`, `SD = 14.134`, `95% CI = [-69.072, -58.518]`, `t = -24.721`, `p = 1e-12`, Cohen's `dz = -4.513`.

## D. Live Gemini 7-Way Benchmark & Limitations
In the live Gemini API 7-way benchmark, `Proposed Framework + RAG + Claim-Level Verification` achieved **`56.4%`** accuracy (vs. `26.0%` Zero-Shot), **`100.0%`** citation accuracy, **`100.0%`** schema adherence, **`100.0%`** abstention accuracy, and **`10.64%`** token-level vocabulary novelty (vs. `48.67%` Zero-Shot, `t = -4.929`, `p = 0.000001`). Token-level novelty (`AutomatedScoringEngine`) penalizes legitimate abstractive synonyms/paraphrases and is distinct from claim-level factual hallucination (`0.0%`). Full `N = 30` live Gemini `E1`–`E9` runs remain unexecuted due to free-tier `429`/`503` rate limits.
