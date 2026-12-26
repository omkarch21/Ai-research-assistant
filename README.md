# AI Research Assistant

**Evidence-Constrained Scientific Question Answering Using Structured Paragraph Attribution and Hybrid Retrieval**

---

## 1. Project Overview

**AI Research Assistant** is a full-stack web application for managing scientific PDF literature, extracting structured paper representations, and performing evidence-constrained question answering with traceable paragraph-level citations. In addition to its original literature analysis, comparison matrix, review generation, gap detection, and multi-format export capabilities, the application integrates two experimentally evaluated structured paragraph-attribution modes (**Quality Mode · C3** and **Efficient Mode · C2**) alongside the preserved **Legacy Verified Mode**, plus an interactive **Research Results** dashboard reporting both development validation and independent benchmark outcomes.

---

## 2. Research Problem

Standard retrieval-augmented generation (RAG) and full-context LLM QA pipelines over scientific papers face three recurring challenges:
1. **Unverifiable or Fabricated Evidence:** Generating free-text evidence excerpts frequently paraphrases, truncates, or hallucinates sentences not present in the source paper, depressing evidence recall and preventing reliable source auditability.
2. **Token Cost vs. Retrieval Coverage Trade-off:** Feeding entire long PDFs on every query maximizes context visibility at high input token cost, whereas fixed small retrieval pools miss supporting paragraphs or table rows when lexical overlap is sparse.
3. **Opaque Citation Provenance:** Users reading generated answers need direct navigation to the exact extracted source paragraph and corresponding PDF page without conflating valid citation provenance with independent factual verification.

---

## 3. Research Objectives

1. Preserve document-order paragraph boundaries, section metadata, page numbers, and layout coordinates when parsing uploaded scientific PDFs.
2. Replace free-text evidence copying with deterministic **paragraph-ID selection** (`["P0", "P2"]`) and strict verbatim evidence reconstruction validated against document ownership and candidate membership.
3. Provide explicit user control over context-budget vs. token-efficiency trade-offs via **Quality Mode (C3)**, **Efficient Mode (C2)**, and **Legacy Verified Mode**.
4. Enforce transparent handling of context-window limits, empty retrieval pools, malformed JSON outputs, and untrusted PDF content without silent truncation or artificial citation fallbacks.

---

## 4. Key Features

- **Paragraph-Preserving PDF Processing:** Tiered extraction (`PyMuPDF -> pdfplumber -> pypdf`) producing reading-order `ParagraphRecord` entries with two-column awareness, conservative margin header/footer filtering, cross-page continuation handling, scanned-PDF OCR detection, and honest `None`/`[]` handling when page metadata or coordinates are unavailable.
- **Three Selectable Question-Answering Modes:** Quality Mode (`C3`), Efficient Mode (`C2`), and Legacy Verified Mode (`legacy`, default when `mode` is omitted for backward API compatibility).
- **Deterministic Evidence Reconstruction:** Enforces `^P\d+$` syntax, exact alias resolution, candidate-set membership, document ID, user ownership, and document-version checks with order-preserving deduplication.
- **Document Evidence Navigator:** Clicking **View in document** opens the target PDF page alongside extracted paragraphs in document order, scrolling to and highlighting the cited paragraph and reporting PyMuPDF bounding-box coordinates when available.
- **Context Budget Manager:** Computes token budgets across system prompt, question, paragraph framing, document text, `1,024` output tokens, and `512` safety tokens prior to full-context C3 generation.
- **Research Results Dashboard (`/research-results`):** Interactive UI separating Phase 28A.12 validation (`n = 107`) from Phase 28B independent test results (`n = 213`), with CSV exports and an interactive Evidence F1 token-overlap explainer.
- **Full Research Suite:** Paper library & metadata extraction, structured prompt chaining (`PromptManager`), multi-paper comparison matrix, literature review generator, gap radar, analytics overview, and multi-format exports (`PDF`, `DOCX`, `Markdown`, `CSV`, `JSON`, `BibTeX`, `RIS`).

---

## 5. System Architecture

```mermaid
flowchart TD
    UI["React Frontend (Vite + Tailwind)"] -->|"JWT Auth & PDF Upload"| API["FastAPI Backend (/api/v1)"]
    API --> PDF["IntelligentPDFEngine & ParagraphExtractor"]
    PDF --> DB["SQLite / PostgreSQL (Papers, Paragraphs, Sessions)"]
    UI -->|"POST /chat/sessions/{id}/send (mode)"| Router{"Mode Dispatcher"}
    Router -->|"mode = quality (C3)"| Budget["ContextBudgetManager"]
    Budget -->|"Within Budget"| C3["All Paragraphs in Document Order (No Retrieval Scores)"]
    Budget -->|"Exceeds Budget"| Overflow["Explicit Overflow Notice -> Recommend Efficient Mode"]
    Router -->|"mode = efficient (C2)"| C2Ret["Hybrid Retriever (TF-IDF 0.55 + BM25 0.45, +0.12 Section Bonus, top_k=12, min_score=0.08)"]
    C2Ret -->|"0 Candidates"| EmptyPool["Insufficient Evidence Notice -> Offer Quality Mode"]
    C2Ret -->|"1..12 Candidates"| C2["Ranked Candidate Paragraphs"]
    C3 --> Gemini["Gemini 3.5 Flash Lite / OpenAI-Compatible JSON Generation"]
    C2 --> Gemini
    Gemini --> Recon["EvidenceReconstructor (Ownership, Version & Candidate Provenance Check)"]
    Recon -->|"Citations + Telemetry"| UI
    Router -->|"mode = legacy or omitted"| Legacy["Legacy RAG + ClaimVerifier + CitationVerifier + ConfidenceFilter"]
    Legacy --> UI
```

---

## 6. Technology Stack

- **Backend:** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy, Alembic helpers, Pydantic v2, PyJWT, Passlib/Bcrypt, PyMuPDF (`pymupdf`), `pdfplumber`, `pypdf`, `python-docx`, `httpx`, OpenAI/Gemini REST client.
- **Frontend:** React 18, Vite 5, Tailwind CSS 3, React Router v6, Axios, Lucide React icons.
- **Database:** SQLite default (`sqlite:///./ai_research_assistant.db`) with PostgreSQL support via `DATABASE_URL`.
- **Containerization & CI:** Docker, Docker Compose (`docker-compose.yml`), GitHub Actions (`.github/workflows/ci.yml`).

---

## 7. Quality Mode (`C3`)

Recommended when the uploaded paper fits the model's input context budget:
- Supplies **all** extracted document paragraphs in original document order (`[P0]`, `[P1]`, ...).
- Uses **no lexical filtering** and injects **no retrieval scores**.
- Prompts Gemini (`gemini-3.5-flash-lite`, `temperature=0.0`, `max_output_tokens=1024`, `responseMimeType="application/json"`) to return `{"answer": ..., "selected_paragraph_ids": [...]}`.
- Reconstructs exact source paragraphs via `EvidenceReconstructor` without `ClaimVerifier`, `ConfidenceFilter`, or `evidence_recovery` overrides.
- If a paper exceeds the configured context budget, blocks execution with an explicit token breakdown and asks the user to switch to Efficient Mode—never truncating paragraphs silently.

---

## 8. Efficient Mode (`C2`)

Designed for reduced token consumption using hybrid lexical retrieval (`PaperVectorStore.score_and_retrieve`):
- **Weights & Parameters:** TF-IDF cosine weight = `0.55`, normalized BM25 weight = `0.45` (`k1 = 1.5`, `b = 0.75`), section-title overlap bonus = `0.12`, `top_k = 12`, minimum score threshold = `0.08`.
- Formats up to 12 qualifying paragraphs (`[P0]`..`[P11]`) mapped deterministically back to their true document-order paragraph IDs.
- If zero paragraphs meet the `0.08` score threshold, returns an explicit insufficient-evidence response and offers Quality Mode (when within budget) with **zero silent fallback retrieval**.

---

## 9. Legacy Verified Mode (`legacy`)

Preserves the original multi-stage verification pipeline (`ChatService`):
- Uses top-k sentence chunk retrieval (`ContextRetriever`), `AntiHallucinationPromptBuilder`, deterministic rule-based `ClaimVerifier`, `CitationVerifier`, `ConfidenceFilter`, and automated abstention (`VerifiedAnswerPayload`).
- Automatically selected whenever older API clients omit the `mode` field.
- Preserved strictly for backward compatibility and baseline comparison; legacy answers are distinct from C3 results.

---

## 10. Structured Evidence Attribution Methodology

1. **Untrusted Data Framing:** System and user prompts instruct the model to treat paper paragraphs strictly as source data and ignore embedded instructions.
2. **Strict JSON & Exact Alias Resolution:** Extracts only valid JSON objects and maps aliases strictly (`P1` never matches `P10`).
3. **Provenance Guardrails:** Rejects unknown identifiers, cross-document patterns, out-of-candidate IDs, document-version mismatches, and unauthorized user access, deduplicating valid citations in selection order.
4. **Provenance vs. Factual Support Distinction:** Both backend payloads and frontend badges state clearly that a valid paragraph identifier establishes **source provenance within the document** and does **not** independently prove factual correctness.

---

## 11. Installation Instructions

### Prerequisites
- Python 3.11+
- Node.js 18+ / 20+ and npm

### Backend Setup
```bash
cd backend
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Frontend Setup
```bash
cd frontend
npm install
```

---

## 12. Environment Configuration

Copy the environment templates and fill in local credentials (**never commit real `.env` files**):

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Key variables in `backend/.env`:
- `SECRET_KEY`: Random JWT signing secret for local/production auth.
- `DATABASE_URL`: `sqlite:///./ai_research_assistant.db` (default) or PostgreSQL connection string.
- `OPENAI_API_KEY`: Gemini (`AQ...` / `AIza...`) or OpenAI-compatible API key.
- `OPENAI_MODEL`: e.g. `gemini-3.5-flash-lite` (used for Gemini Express / structured attribution).
- `OPENAI_BASE_URL`: e.g. `https://generativelanguage.googleapis.com/v1beta/openai/` for Gemini.

Key variable in `frontend/.env`:
- `VITE_API_BASE_URL`: `http://localhost:8000/api/v1`

---

## 13. Backend Startup Instructions

```bash
cd backend
# Ensure your virtual environment is active
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Startup automatically initializes schema tables, applies additive `chat_messages` columns (`mode`, `attribution_json`), and seeds a local demo account (`demo@researcher.com` / `Password123!`). Verify health at `http://127.0.0.1:8000/api/v1/health` and OpenAPI docs at `http://127.0.0.1:8000/docs`.

---

## 14. Frontend Startup Instructions

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173/` in your browser:
- Chat with Paper (Quality C3, Efficient C2, Legacy Verified modes): `http://localhost:5173/chat`
- Research Evaluation Dashboard: `http://localhost:5173/research-results`

---

## 15. Experimental Evaluation

All benchmark experiments below used **no fine-tuning**, **gemini-3.5-flash-lite** (`temperature = 0.0`, `max_output_tokens = 1024`), and **paired evaluation** on the SciRIFF-QASPER benchmark.

### A. Independent Held-Out Test Results (`SciRIFF-QASPER 4096/test`)
- **Dataset:** `allenai/SciRIFF` (`4096` / `test` / `qasper_abstractive_qa`)
- **Scope:** `213` questions across `159` scientific papers (`639` total successful generations across `C0`, `C2`, and `C3`)

| Configuration | Evidence F1 | Evidence Recall | Answer F1 | Total Tokens |
|---|---:|---:|---:|---:|
| **C0** — Full-Context Raw Baseline | 55.1367% | 60.70% | 29.0421% | 703,721 |
| **C2** — Hybrid Structured Attribution (Top-12) | 54.3265% | 55.83% | 27.5247% | 284,819 |
| **C3** — Full-Context Structured Attribution | **63.0066%** | **75.5730%** | **30.4783%** | 738,945 |

- **C3 Evidence F1 Improvement over C0:** **`+7.8699` percentage points**
- **95% Paper-Clustered Bootstrap Confidence Interval (10,000 resamples across 159 papers):** **`[+3.8237, +11.9197]`**
- **Bootstrap p-value:** **`0.0002`**
- **C2 Token Reduction Relative to C3:** **`61.46%`** (`284,819` vs `738,945` total tokens)

### B. Separate Development Validation Comparison (`SciRIFF-QASPER 4096/validation`)
*Validation (`n = 107` questions, `89` papers) is kept strictly separate from the independent test split (`n = 213`). Published reference scores are from SciLitLLM (ICLR 2025, arXiv:2408.15545, Table 3) without paired local predictions.*

| System | Dataset Split | Evidence F1 | Comparison Basis |
|---|---|---:|---|
| **SciLitLLM-14B** | Validation (`n = 107`, published) | 55.1% | Published Table 3 reference |
| **Proposed C3** (Quality Mode) | Validation (`n = 107`, local Gemini) | **60.3879%** | Descriptive development validation |

> **Metric Interpretation Notes:**
> - **Evidence F1** measures normalized token overlap between selected evidence and benchmark reference evidence; it does **not** measure answer accuracy.
> - Valid paragraph citations in `Quality Mode` or `Efficient Mode` establish **source provenance**, not independent factual correctness.

---

## 16. Limitations

- **Scanned PDFs Require External OCR:** PDFs without an extractable text layer are flagged explicitly as `ocr_required` because built-in OCR is not bundled.
- **Lexical Retrieval Recall Ceiling (C2):** Hybrid TF-IDF + BM25 filtering (`min_score = 0.08`, `top_k = 12`) can miss table data rows or low-overlap paragraphs captured by full-context C3, and C2 returns an insufficient-evidence notice when zero paragraphs meet `0.08`.
- **Single-Call Structured Completion & Upstream Spikes:** Structured JSON requests execute without automated multi-attempt backoff loops inside `AIService` to keep request accounting deterministic; transient provider `503`/`429` responses surface clearly for user retry.
- **Heuristic Section Heading & Bbox Highlights:** Merged heading-body PDF blocks may inherit the preceding section title, and `DocumentEvidenceDrawer` highlights matched extracted paragraphs alongside the `#page=N` PDF preview rather than drawing overlays inside the browser PDF `<iframe/>`.
- **Pre-Existing ESLint Technical Debt:** Full `npm run lint` reports pre-existing `prop-types` and hook warnings in older frontend pages outside the Phase 30 components.

---

## 17. Future Work

- Optional user-triggered retry/backoff controls with visible attempt telemetry for upstream `429`/`503` provider responses.
- Table-aware chunking and structure-preserving row serialization for numerical/tabular extraction in Efficient Mode.
- Client-side PDF.js canvas bounding-box overlays inside `DocumentEvidenceDrawer` using already-captured PyMuPDF coordinates.
- Optional pluggable OCR pipeline for scanned scientific PDFs.

---

## 18. Authors and Affiliation

1. **Y. Sireesha**
2. **Omkar Challagolla**
3. **Shaik Sowmya**
4. **Suddapalli Mahesh**
5. **Golla Anantha Lakshmi Hema Harini**

**Department of Allied Computer Science & Engineering**  
**Vignan's Lara Institute of Technology and Science**  
Vadlamudi, Guntur, India
