# Hallucination Reduction & Claim-Level Verification Report

- **Corpus Evaluated:** 100 papers (deterministic reproducible run)
- **Total Claims Evaluated:** 4905
- **Overall Hallucination Rate:** 52.29%
- **Overall Factual Accuracy:** 17.08%
- **Overall Citation Precision:** 100.0%

## Strategy Comparison

| Strategy | Hallucination (%) | Factual Acc (%) | Evidence Cov (%) | Citation Prec (%) | Schema (%) |
|---|---:|---:|---:|---:|---:|
| Zero-Shot | 39.75% | 7.0% | 7.0% | 100.0% | 25.0% |
| Basic | 52.33% | 25.88% | 25.88% | 100.0% | 41.67% |
| Chain-of-Thought | 87.28% | 1.92% | 1.92% | 100.0% | 66.67% |
| Few-Shot | 73.79% | 8.31% | 8.31% | 100.0% | 66.67% |
| Proposed Reusable Structured Prompting Framework | 0.0% | 39.27% | 39.27% | 100.0% | 100.0% |
