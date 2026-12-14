# Batch 2 Execution Report — Live Gemini Pilot (`8` New Papers; `28 / 50` Cumulative)

**Model:** `gemini-3.5-flash-lite` (`RPM = 15`) | **Requested Batch Cap:** `20` papers | **Completed in Batch 2:** `8` new papers (`paper_id`s: `352, 395, 413, 418, 496, 519, 536, 538`) | **Failed Papers:** `0` | **Remaining:** `22` papers  
**Pause Reason:** Cleanly paused by `DailyQuotaExhaustedError` after reaching the `500 RPD` free-tier daily quota (`356` Batch 1 + `142` Batch 2 = `498` requests in the quota window). Batch 3 has **not** been started.  
**Domains Covered in Batch 2:** Data Science (`3`), Software Engineering (`3`), Cyber Security (`2`)  
**Saved Batch 2 Data:** `benchmarks/evaluation_1000/pilot_50/batch2_results.json`

---

## 1. Batch 2 API Usage & Execution Statistics
- **Successful Requests:** `138`
- **Failed Requests:** `4` (`3` transient retries + `1` daily quota `HTTP 429` pause)
- **Retries:** `3`
- **Cache Hits:** `0`
- **Daily Quota Pauses:** `1` (`resume_state.json` saved cleanly at `28/50` completed, `22` remaining)
- **Estimated Token Consumption (Batch 2):** `116,876` input + `35,646` output = **`152,522` total tokens**

## 2. Batch 2 Strategy-Wise Results (`8` Papers × `10` Questions = `80` Questions/Strategy)

| Strategy | Raw Halluc. % (bad/raw) | Final Halluc. % (bad/final) | Completeness % (ans/64) | Unans. Abstention % (abst/16) | Citation Prec. % (val/tot) | Avg Lat (ms) | Total Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Zero-Shot | 23.16% (22/95) | 23.16% (22/95) | 92.19% (59/64) | 0.00% (0/16) | 100.0% (75/75)* | 753.40 | 22,150 |
| Basic | 19.35% (18/93) | 19.35% (18/93) | 89.06% (57/64) | 0.00% (0/16) | 100.0% (73/73)* | 572.53 | 21,800 |
| Chain-of-Thought | 25.81% (24/93) | 25.81% (24/93) | 92.19% (59/64) | 6.25% (1/16) | 100.0% (74/74)* | 564.29 | 22,490 |
| Few-Shot | 21.98% (20/91) | 21.98% (20/91) | 93.75% (60/64) | 0.00% (0/16) | 100.0% (76/76)* | 568.83 | 21,520 |
| **Proposed Framework** | **12.50% (12/96)** | **0.00% (0/85)** | **73.44% (47/64)** | **100.00% (16/16)** | **100.0% (94/94)** | **3,295.66** | **62,518** |

## 3. Citation Metric Limitations & Human Annotation Boundary
- *\*Baseline Citation Precision (`100.0%`):* Baselines attach the source abstract (`section="Abstract", page=1`) as a single pointer, which satisfies `CitationVerifier` existence/page/excerpt checks even when baseline answers contain unsupported claims (`19.35%–25.81%`).
- **Automated vs. Human-Annotated Metrics:** Overall 4-class `ClaimVerifier` precision/recall on answerable questions requires independent human ground-truth labels (not automated self-judging). On the objective unanswerable negative subset (`Q9`–`Q10`), baseline negative recall was `91.67%` (`11/12`) for Zero-Shot, `75.0%` (`9/12`) for Basic, `84.62%` (`11/13`) for CoT, and `90.0%` (`9/10`) for Few-Shot; Proposed abstained `16/16` (`100.0%`).

## 4. Comparison: Corrected Batch 1 (`20` Papers) vs. Batch 2 (`8` Papers)

| Strategy | Batch 1 Raw / Final Halluc. | Batch 2 Raw / Final Halluc. | Batch 1 Comp. / Abst. | Batch 2 Comp. / Abst. |
|---|---|---|---|---|
| Zero-Shot | `23.88%` / `23.88%` | `23.16%` / `23.16%` | `86.25%` / `2.50%` | `92.19%` / `0.00%` |
| Basic | `20.00%` / `20.00%` | `19.35%` / `19.35%` | `92.50%` / `0.00%` | `89.06%` / `0.00%` |
| Chain-of-Thought | `25.93%` / `25.93%` | `25.81%` / `25.81%` | `91.88%` / `2.50%` | `92.19%` / `6.25%` |
| Few-Shot | `20.41%` / `20.41%` | `21.98%` / `21.98%` | `88.12%` / `0.00%` | `93.75%` / `0.00%` |
| **Proposed Framework** | **`15.29%` / `0.00%`** | **`12.50%` / `0.00%`** | **`81.88%` / `100.00%`** | **`73.44%` / `100.00%`** |

**Observation:** Across both independent batches (`28` papers total), the Proposed Framework achieved **`0.00%` final delivered hallucination** (`0/219` in Batch 1, `0/85` in Batch 2) and **`100.00%` unanswerable abstention** (`40/40` and `16/16`), while baselines remained at `19.35%–25.93%` hallucination and `0.00%–6.25%` abstention.
