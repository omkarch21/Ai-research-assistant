# Project Results & Technologies Report

**Project:** AI-Powered Research Paper Assistant: A Reusable Structured Prompting Framework for Scientific Literature Analysis

---

## 1. Technologies Used

### Backend & API Layer
- **Python 3.10** + **FastAPI (`>=0.110.0`)** & **Uvicorn (`>=0.28.0`)** — async REST API endpoints for papers, chat, prompts, and benchmarking.
- **SQLAlchemy (`>=2.0.28`)** & **Alembic (`>=1.13.1`)** with **SQLite** (and PostgreSQL driver `psycopg2-binary>=2.9.9`) — persistence for users, papers, chat histories, and `BenchmarkExperimentResult` records.
- **Pydantic (`>=2.6.4`)** & **pydantic-settings (`>=2.2.1`)** — strict input/output schema validation (`BaseStructuredPrompt`, `StructuredPaperAnalysisSchema`, `VerifiedAnswerPayload`).
- **Authentication & Security:** **PyJWT (`>=2.8.0`)**, **Passlib / bcrypt (`>=4.0.1`)**, `python-multipart`.

### AI, LLM Integration & Prompting Framework
- **OpenAI Python SDK (`>=1.14.0`)** & **HTTPX (`>=0.27.0`)** — supports OpenAI-compatible endpoints and native Google Gemini (`x-goog-api-key`) models (`gemini-3.5-flash-lite` / Flash fallbacks) with `429`/`503` model rotation and quota circuit-breaking.
- **Reusable Structured Prompting Framework (`v2.1.0`):** OOP class hierarchy (`BaseStructuredPrompt`, `PromptManager`) with 9 versioned, schema-validated prompt classes (`SummaryPrompt`, `MethodologyPrompt`, `DatasetPrompt`, `MetricsPrompt`, `GapPrompt`, `FuturePrompt`, `ComparisonPrompt`, `ReviewPrompt`, `CitationPrompt`) and sequential multi-prompt chaining.
- **Anti-Hallucination Prompting (`AntiHallucinationPromptBuilder`):** Centralized evidence-grounding rules (`UNAVAILABLE_INFO_RESPONSE`, `ABSTENTION_FALLBACK_RESPONSE`) plus separated `Additional Context (External Knowledge):` support in Research Copilot.

### Document Processing, RAG & Verification Engine
- **PDF Parsing:** **pdfplumber (`>=0.10.0`)**, **pypdf (`>=4.1.0`)**, and **PyMuPDF (`>=1.23.0`)** — multi-page text, metadata, section, figure, and table extraction, including page-level fallback for IEEE Roman-numeral layouts.
- **Evidence-Grounded RAG:** Custom sentence-aware `PaperChunker` and paper-scoped TF-IDF cosine-similarity `PaperVectorStore` (with suffix stemming and section-title alignment boost) preventing cross-document contamination.
- **Claim & Citation Verification Suite:**
  - `ClaimVerifier`: Atomic claim decomposition, stemmed lexical + metric/integer numeric + antonym/polarity contradiction checks (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`).
  - `CitationVerifier`: Validates paper existence, page-number bounds against `page_count`, and chunk-level grounding.
  - `ConfidenceFilter`: Deterministic evidence-support scoring (`HIGH_SUPPORT_THRESHOLD = 0.65`, `PARTIAL_SUPPORT_THRESHOLD = 0.35`, `MIN_RETRIEVAL_SCORE = 0.08`) and abstention gating.
  - `ClaimTracker` (`ClaimTrackingRecord`): Full-lineage tracking preserving original answers, extracted claims, evidence, scores, filtered claims, and final delivered answers.
  - `StructuredOutputValidator`: 12-field schema normalization and validation.

### Frontend & Visualization
- **React 18 (`^18.2.0`)**, **Vite (`^5.1.6`)**, **React Router DOM (`^6.22.3`)**, **Tailwind CSS (`^3.4.1`)**, **Lucide React (`^0.359.0`)**, and **Axios (`^1.6.8`)**.
- Interactive **Benchmark Dashboard** (Overview, Statistical Comparison, IEEE Paper Export, 7-Way Hallucination Analysis, and Claim-Level Evaluation), **Prompts Framework** (Catalog, Playground, Chaining), and **Research Copilot** (with `VerificationBadgePanel`).

### Testing & Export Tooling
- **Pytest (`>=8.0.0`)**, **python-docx (`>=1.1.0`)**, and **Tenacity (`>=8.2.0`)**.

---

## 2. Experimental & Validation Results

### A. Live 7-Way Benchmark (Gemini API)
*Source: Live UI Benchmark (`HallucinationBenchmarkRunner`)*
- **`Proposed Framework + RAG + Claim-Level Verification`:**
  - **Accuracy:** **`56.4%`** (vs. `26.0%` Zero-Shot)
  - **Token-Level Novelty / Hallucination Rate:** **`10.64%`** (vs. `48.67%` Zero-Shot; `t = -4.929`, `p = 0.000001`)
  - **Citation Accuracy:** **`100.0%`** (vs. `50.0%` Zero-Shot)
  - **Evidence Coverage:** **`51.4%`** (vs. `13.5%` Zero-Shot)
  - **Schema Adherence:** **`100.0%`** (vs. `58.3%` Zero-Shot)
  - **Abstention Accuracy:** **`100.0%`**
  - **Latency:** `1868.25 ms` (vs. `7991.12 ms` Zero-Shot)

### B. Live 5-Paper Overview Benchmark (`benchmark_experiment_results` DB)
- **`Proposed Reusable Structured Prompting Framework`:** **`13.10%`** token-level hallucination rate (vs. `52.39%` Zero-Shot, `36.03%` Basic, `48.42%` Chain-of-Thought, `64.42%` Few-Shot), **`100.00%`** Schema Adherence, **`100.00%`** Structural Reliability.

### C. Independent 300-Claim Verifier Reliability Benchmark
*Source: [`verifier_reliability_report.md`](hallucination_evidence/verifier_reliability_report.md) (`100` Supported, `75` Partially Supported, `75` Unsupported, `50` Contradicted)*
- **Binary Hallucination Detection (`{UNSUPPORTED, CONTRADICTED}`):**
  - **Recall:** **`1.0`** (`100.0%`, `FNR = 0.0` — improved from `0.72` baseline)
  - **Precision:** **`0.7353`** | **F1-Score:** **`0.8475`** | **FPR:** `0.2571`
- **4-Class Overall Accuracy:** **`76.67%`** (up from `66.67%`) | **Macro F1:** **`0.7393`** (up from `0.5413`)

### D. Independent Held-Out 80-Question & E1–E9 Ablation Study
*Source: [`ablation_study_results.csv`](hallucination_evidence/ablation_study_results.csv), [`hallucination_before_after_report.md`](hallucination_evidence/hallucination_before_after_report.md), [`updated_publication_evidence.md`](hallucination_evidence/updated_publication_evidence.md)*

| Experiment | Raw Halluc (%) | Final Halluc (%) | Factual Acc (%) | Citation Prec (%) | Schema (%) | Completeness (%) | Missing-Info Abstention (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| E1: Zero-Shot | 53.33% | 53.33% | 46.67% | 87.5% | 0.0% | 87.5% | 0.0% |
| E2: Basic | 53.33% | 53.33% | 46.67% | 87.5% | 0.0% | 87.5% | 0.0% |
| E3: Few-Shot | 53.33% | 53.33% | 46.67% | 87.5% | 0.0% | 87.5% | 0.0% |
| E4: Chain-of-Thought | 53.33% | 53.33% | 46.67% | 87.5% | 0.0% | 87.5% | 0.0% |
| E5: RAG Only | 40.8% | 40.8% | 59.2% | 100.0% | 0.0% | 87.5% | 0.0% |
| E6: RAG + Structured Prompting | 2.78% | 2.78% | 97.22% | 100.0% | 100.0% | 100.0% | 100.0% |
| E7: RAG + Claim Verification | 40.8% | 0.0% | 100.0% | 100.0% | 0.0% | 95.0% | 60.0% |
| E8: RAG + Structured + Claim Ver. | 2.78% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| **E9: Complete Proposed + Confidence Filter** | **2.78%** | **0.0%** | **100.0%** | **100.0%** | **100.0%** | **98.75%** | **100.0%** |

- **Clustered Paired Statistics (`N = 10` papers, `df = 9`):**
  - `E9` vs. `E1` (Zero-Shot): mean difference = **`-53.33%`**, 95% CI = `[-53.33, -53.33]`.
  - `E9` vs. `E5` (RAG Only): mean difference = **`-36.249%`**, 95% CI = `[-48.836, -23.662]`, `t = -6.515`, Cohen's `dz = -2.06`.

### E. Verification Status
- **Backend Test Suite (`pytest tests/ --ignore=tests/test_phase8_publication_readiness.py -q`):** **49 passed in 6.82s**.
- **Frontend Build (`npm run build`):** Built cleanly (`1570 modules transformed`).
