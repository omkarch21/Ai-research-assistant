# Gemini API Usage Audit — 50-Paper Pilot & 1,000-Paper Scale

## 1. Existing Gemini / LLM Call Sites in Codebase

| File | Symbol / Method | Purpose | Underlying Endpoint / Client |
|---|---|---|---|
| `backend/app/services/ai_engine/ai_service.py` | `AIService._call_vertex_express_api` | Structured 17-field JSON paper analysis | Native Gemini `generateContent` (`generativelanguage.googleapis.com` / `aiplatform.googleapis.com`) |
| `backend/app/services/ai_engine/ai_service.py` | `AIService._call_openai_api` | OpenAI-compatible chat completion | `AsyncOpenAI` (`tenacity` 3-attempt exponential retry) |
| `backend/app/services/ai_engine/ai_service.py` | `AIService.generate_chat_completion` | Conversational / QA completion | Native Gemini `generateContent` (for `AQ.*` keys) or `AsyncOpenAI` |
| `backend/app/services/benchmarking/baselines.py` | `PromptingBaselines.run_{zero_shot,basic,chain_of_thought,few_shot,proposed_structured_framework}` | 5 prompting baseline runners | Calls `ai_service.analyze_paper_content(...)` |
| `backend/app/services/benchmarking/eval_1000_pilot.py` | `_run_baseline_for_paper`, `_run_proposed_for_paper` | 50-paper 5-strategy pilot | Calls `PromptingBaselines` + `ai_service.generate_chat_completion(...)` |
| `backend/app/services/prompt_framework/base_prompt.py` | `BaseStructuredPrompt.execute` | Reusable structured prompt runner | Calls `generate_chat_completion` / `analyze_paper_content` |
| `backend/app/services/chat_engine/chat_service.py` | `ChatService.answer_question` | Research Copilot QA | Calls `ai_service.generate_chat_completion` |
| `backend/app/services/comparison_engine/comparison_service.py` | `ComparisonService` | Multi-paper comparison | Calls `ai_service.analyze_paper_content` |
| `backend/app/services/paper_service.py` | `PaperService` | Single-paper ingestion analysis | Calls `ai_service.analyze_paper_content` |

## 2. Root Causes of Excessive Quota Consumption Identified

1. **Silent Multi-Model Retry Fan-Out (`ai_service.py` lines 91–97):** On HTTP `429` or `503`, `_call_vertex_express_api` looped over 3 alternative models (`gemini-flash-lite-latest`, `gemini-2.5-flash-lite`, `gemini-flash-latest`), multiplying each rate-limited request into **4 API requests** and risking model inconsistency.
2. **Unthrottled Concurrency (`Semaphore(3)`):** Bursting concurrent requests exceeded the free-tier `15 RPM` limit (`gemini-3.5-flash-lite`) and `5 RPM` limit (`gemini-3.8-flash`), triggering `429` storms.
3. **No Daily Quota Pause / Circuit-Breaker:** Google's `429` `"You exceeded your current quota"` was not tripping `_quota_exhausted` in `ai_service.py` and kept retrying across all remaining papers.
4. **No Request-Level Cache:** Re-running or resuming after interruption re-submitted identical `(model, temperature, system_prompt, user_prompt)` payloads.
5. **Retrieval / Verification Calls:** `PaperVectorStore.score_and_retrieve`, `ClaimVerifier`, `CitationVerifier`, `EvidenceRecoveryEngine`, and `ConfidenceFilter` are **100% local/deterministic** (`0` Gemini API calls).

## 3. API Calls Per Paper by Strategy (Methodology-Preserving)

- **Zero-Shot:** `2` calls/paper (`1` structured 17-field extraction + `1` batched 2-question unanswerable check)
- **Basic Prompting:** `2` calls/paper (`1` structured + `1` batched unanswerable)
- **Chain-of-Thought:** `2` calls/paper (`1` structured + `1` batched unanswerable)
- **Few-Shot:** `2` calls/paper (`1` structured + `1` batched unanswerable)
- **Proposed Reusable Structured Prompting Framework:** `8–10` calls/paper (`8` answerable RAG-grounded QA calls + `0–2` unanswerable calls; early retrieval abstention when `max_rel < 0.08` skips LLM calls cleanly)
- **Total per paper:** **`16–18` Gemini API calls/paper** (average `~17` calls/paper).

## 4. Estimated Total API Calls Across Evaluation Scales

| Scale | Papers | Baseline Calls (4 × 2/paper) | Proposed RAG Calls (~8–10/paper) | Estimated Total API Calls | Days @ 500 RPD (`gemini-3.5-flash-lite`) |
|---|---:|---:|---:|---:|---:|
| **1 paper** | 1 | 8 | 8–10 | **16–18** | < 1 day (~1.2 min @ 15 RPM) |
| **10 papers** | 10 | 80 | 80–100 | **160–180** | < 1 day (~12 min @ 15 RPM) |
| **50 papers (Pilot)** | 50 | 400 | 400–500 | **800–900** | ~2 daily quota windows (~56–60 min active time @ 15 RPM) |
| **250 papers** | 250 | 2,000 | 2,000–2,500 | **4,000–4,500** | ~9 daily quota windows |
| **1,000 papers** | 1,000 | 8,000 | 8,000–10,000 | **16,000–18,000** | ~36 daily quota windows |
