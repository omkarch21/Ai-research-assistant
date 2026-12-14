# Latency Component Analysis (`28` Papers)

**Measurement Boundary:** HTTP latencies (`gemini_requests.jsonl`), total per-question latencies (`checkpoint_results.json`), and local CPU component timings (`task-2967`, `0` API calls on `5` papers / `40` questions) are **directly measured**. The `15 RPM` throttle wait is **derived** (`Total - HTTP - Local CPU`).

## 1. Component Latency Breakdown (Proposed Framework)

| Component | Status | Mean Latency (ms) | Share of Answered Total | Notes |
|---|---|---:|---:|---|
| **Retrieval (`PaperVectorStore.score_and_retrieve`)** | **Measured** | `78.97 ms` (`70.22 ms` on early abstentions) | `2.1%` | Re-tokenizes/scores chunks per query |
| **Gemini HTTP Round-Trip** | **Measured** | `706.07 ms` (median `676.94 ms`) | `18.4%` | Actual Gemini API inference + network |
| **Claim Verification (`ClaimVerifier`)** | **Measured** | `5.31 ms` | `0.1%` | Fast local regex/token matching |
| **Evidence Recovery (`EvidenceRecoveryEngine`)** | **Measured** | `143.85 ms` (when triggered: `125/224` Qs) | `~2.1%` amortized (`3.7%` when run) | Re-scores all paper chunks per rejected claim |
| **Confidence Filtering (`ConfidenceFilter`)** | **Measured** | `0.02 ms` | `< 0.01%` | Deterministic threshold check |
| **15 RPM Throttle Sleep (`_throttle()`)** | **Derived** | `~2,905 ms` | **`~75.7%`** | `60s / 15 RPM = 4,000 ms` min spacing per sequential call |
| **Total Answered Question (Proposed)** | **Measured** | **`3,839.41 ms`** (median `4,019.18 ms`) | `100.0%` | `3,258.06 ms` on LLM-abstained; `70.22 ms` on early `< 0.08` abstentions |

## 2. Why Baselines Appear ~5–6× Faster Per Question
- Baselines (`Zero-Shot`, `Basic`, `CoT`, `Few-Shot`) issue **`2` Gemini calls per paper** (`1` 17-field JSON extraction covering `Q1–Q8` + `1` batched JSON call covering `Q9–Q10`), with a measured HTTP latency of **`1,451.03 ms`** per call.
- Amortized over `10` questions/paper, baselines average **`564–784 ms` per question**, whereas Proposed issues **`8–10` sequential calls per paper** (`1` per retrieved question), forcing every question to pay its own `4.0s` RPM window.
