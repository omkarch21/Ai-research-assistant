# Batch 1 Execution Report — 50-Paper Live Gemini Pilot (`20 / 50` Papers)

**Model:** `gemini-3.5-flash-lite` (locked across all 5 strategies)  
**RPM Limit:** `15` | **Batch Cap:** `20` papers | **Status:** Batch 1 Complete (`30` papers remaining; Batch 2 & 3 **not** started)  
**Domains Covered in Batch 1:** Machine Learning (`8`), Artificial Intelligence (`8`), Data Science (`4`)

---

## 1. API Usage & Execution Statistics
- **Completed Papers:** `20` / `50` (`0` failed papers; `30` remaining)
- **Total HTTP Requests Logged (`gemini_requests.jsonl`):** `356` (`355` HTTP `200`, `1` HTTP `503`)
- **Successful Requests:** `355`
- **Failed / Retried Requests:** `1` (`1` retry, succeeded on retry)
- **Cache Hits:** `0` (first-time cold run on 20 unique papers)
- **Daily Quota Pauses:** `0`
- **Estimated Token Consumption:** `294,508` input + `85,864` output = **`380,372` total tokens**

## 2. Strategy-Wise Benchmark Results (Live Gemini, `20` Papers × `10` Questions = `200` Questions/Strategy)

| Strategy | Raw Halluc. % (bad/raw) | Final Halluc. % (bad/final) | Completeness % (ans/160) | Unans. Abstention % (abst/40) | Citation Prec. % (val/tot) | Avg Lat (ms) | Total Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Zero-Shot | 23.88% (48/201) | 23.88% (48/201) | 86.25% (138/160) | 2.50% (1/40) | 100.0% (177/177) | 784.31 | 54,180 |
| Basic | 20.00% (41/205) | 20.00% (41/205) | 92.50% (148/160) | 0.00% (0/40) | 100.0% (188/188) | 600.96 | 53,560 |
| Chain-of-Thought | 25.93% (56/216) | 25.93% (56/216) | 91.88% (147/160) | 2.50% (1/40) | 100.0% (186/186) | 616.01 | 55,590 |
| Few-Shot | 20.41% (40/196) | 20.41% (40/196) | 88.12% (141/160) | 0.00% (0/40) | 100.0% (181/181) | 580.39 | 53,990 |
| **Proposed Framework** | **15.29% (37/242)** | **2.67% (6/225)** | **81.88% (131/160)** | **100.00% (40/40)** | **100.0% (274/274)** | **3,711.14** | **163,108** |

## 3. Metrics Requiring Additional Human Annotation
- **Overall 4-Class `ClaimVerifier` Precision & Recall (Answerable Questions):** Requires independent human ground-truth claim annotation rather than using `ClaimVerifier` as its own judge.
  - *Automated unanswerable-question (`Q9`–`Q10`) negative recall observed on baselines:* Zero-Shot `92.86%` (`26/28`), Basic `90.0%` (`18/20`), Chain-of-Thought `85.19%` (`23/27`), Few-Shot `73.91%` (`17/23`). Proposed abstained `40/40` (`0` unanswerable claims passed to verifier).
- **Baseline Citation Precision Note:** Baselines attach the source abstract (`section="Abstract", page=1`), which satisfies `CitationVerifier` existence/page/excerpt checks (`100.0%`) even when claims in the generated answer are unsupported.

## 4. Integrity & Preservation Check
- `dataset.json`, `benchmark_results.csv`, `benchmark_results.json`, `docs/phase11_research_validation/`, `docs/phase12_audit/`, retrieval weights, and verifier/confidence thresholds remain completely untouched (`git status --short` clean).
- Checkpointed outputs preserved in `checkpoint_results.json`, `resume_state.json`, `gemini_cache.json`, and `gemini_requests.jsonl`.
