# AI-Powered Research Paper Assistant
### A Reusable Structured Prompting Framework for Scientific Literature Analysis

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0-emerald.svg)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19.0.0-blue.svg)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4.1-cyan.svg)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An end-to-end, production-ready full-stack application designed to automate scientific literature analysis, structured information extraction, literature review generation, multi-paper matrix comparison, research gap detection, and interactive Q&A.

---

## ⭐️ Novelty & Main Research Contribution (Phase 5)

The core scientific novelty of this project is the **Reusable Structured Prompting Framework** (`app/services/prompt_framework/`):
- **Object-Oriented Architecture**: Standardized abstract base class `BaseStructuredPrompt` enforcing input/output Pydantic schema validation.
- **10 Independent Prompt Classes**: Versioned prompt templates (`SummaryPrompt`, `MethodologyPrompt`, `DatasetPrompt`, `MetricsPrompt`, `GapPrompt`, `FuturePrompt`, `ComparisonPrompt`, `ReviewPrompt`, `CitationPrompt`).
- **Prompt Chaining Engine**: Sequential pipeline execution where output from step `i` enriches context for step `i+1`.
- **Telemetry Logging**: Execution latency tracking, schema validation status logging, and token optimization metrics.

---

## 🚀 Key Features (Completed Across All 12 Phases)

1. **Phase 1: Foundation & Authentication Core**:
   - JWT Auth, Bcrypt hashing, Protected Routes, Profile management, Dark Mode.
2. **Phase 2: PDF Upload & Auto-Metadata Module**:
   - Drag-and-drop upload, PyPDF metadata extraction (Title, Authors, Abstract, Journal, Year, DOI), paper library search & filters.
3. **Phase 3: Intelligent PDF Processing Engine**:
   - PyMuPDF (`fitz`) & `pdfplumber` engine extracting 14 academic sections, figures, and table matrices into structured JSON.
4. **Phase 4: AI Analysis Engine (OpenAI API)**:
   - Async OpenAI service with `tenacity` exponential retries, 17 structured JSON insight fields, and offline fallback synthesizer.
5. **Phase 5: Reusable Structured Prompting Framework**:
   - `PromptManager`, 10 versioned prompt classes, validation, telemetry, and prompt chaining pipelines.
6. **Phase 6: Conversational AI Assistant (Research Copilot)**:
   - Multi-turn paper Q&A chat sessions, pre-set query pills, and automatic paper section source citations (`[Section 4, Page 4]`).
7. **Phase 7: Multi-Paper Comparison Engine**:
   - Side-by-side comparative table matrix across 14 scientific dimensions, performance bar charts, and CSV export.
8. **Phase 8: Publication Literature Review Generator**:
   - 8-section literature review manuscript generator supporting **IEEE**, **APA**, **BibTeX**, and **MLA** citations + **DOCX Word** export.
9. **Phase 9: Intelligent Research Gap Radar**:
   - Automatically detects missing work, weaknesses, unsolved problems, severity progress meters, candidate **Thesis Topics**, and **Target Publication Ideas**.
10. **Phase 10: Modern Analytics Dashboard**:
    - Real-time literature statistics, SVG Donut domain chart, Dataset/Algorithm rankings, Publication timeline, and Heatmap matrix.
11. **Phase 11: Universal Multi-Format Export Center**:
    - 7 Export formats (`PDF`, `DOCX`, `Markdown`, `CSV`, `JSON`, `BibTeX`, `RIS`) + Batch export hub.
12. **Phase 12: Production Deployment & Security**:
    - Security headers middleware, Docker containerization, GitHub Actions CI/CD pipeline, Vercel/Render deployment manifests, and comprehensive documentation.

---

## 🛠️ Technology Stack

- **Frontend**: React 19, Vite, Tailwind CSS, React Router v6, Axios, Lucide Icons.
- **Backend**: FastAPI, Python 3.12, PyMuPDF (`fitz`), `pdfplumber`, `pypdf`, `openai`, `tenacity`, `python-docx`.
- **Database**: PostgreSQL / SQLite (SQLAlchemy ORM + Alembic migrations).
- **Authentication**: JWT (JSON Web Tokens), Bcrypt password hashing.
- **DevOps**: Docker, Docker Compose, GitHub Actions, Vercel, Render.

---

## 💻 Quick Start & Installation

### Option A: Local Development
1. **Clone the repository**:
   ```bash
   git clone <repo-url>
   cd ai-research-assistant
   ```

2. **Backend Setup**:
   ```bash
   cd backend
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```

3. **Frontend Setup**:
   ```bash
   cd ../frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:5173` in your browser.

---

## 📖 Documentation Directory

- [API_DOCUMENTATION.md](file:///C:/Users/DELL/.gemini/antigravity/scratch/ai-research-assistant/API_DOCUMENTATION.md) — Complete REST API Specification
- [DEPLOYMENT_GUIDE.md](file:///C:/Users/DELL/.gemini/antigravity/scratch/ai-research-assistant/DEPLOYMENT_GUIDE.md) — Step-by-Step Vercel, Render, Docker & CI/CD Deployment Guide

---

## 📊 Preliminary 50-Paper Gemini Pilot Status (28 / 50 Papers Completed — In Progress)

> **Note:** The metrics below are **preliminary 28-paper results** (`Batch 1: 20` + `Batch 2: 8`) from the ongoing 50-paper `gemini-3.5-flash-lite` pilot (`dataset/evaluation_1000/`), **not** final 50-paper results. The remaining **22 papers** of the 50-paper pilot are incomplete (paused at the 500 RPD free-tier quota).

- **Completed Papers:** `28 / 50` (`224` answerable questions + `56` unanswerable questions evaluated per strategy)
- **Proposed Raw Hallucination Rate:** `14.50%` (`49 / 338` raw claims)
- **Proposed Delivered Hallucination Rate:** `0.00%` (`0 / 304` delivered claims, based on automated verification)
- **Answerable-Question Coverage:** `79.46%` (`178 / 224`)
- **False Abstention Rate:** `20.54%` (`46 / 224`)
- **Unanswerable Abstention Recall:** `100.00%` (`56 / 56`)
- **Human Annotation Status:** Pending (required for human-grounded `ClaimVerifier` precision/recall and evidence retrieval recall; see `benchmarks/evaluation_1000/pilot_50/human_annotation_protocol.md`)

---

## 📜 License
This project is licensed under the MIT License.
