# ClaimVerifier Reliability Report (300-Claim Annotated Benchmark)

- **Total Annotated Claims:** 300 (100 Supported, 75 Partially Supported, 75 Unsupported, 50 Contradicted)
- **4-Class Overall Accuracy:** 76.67%
- **4-Class Macro F1:** 0.7393

## Binary Hallucination Detection (`{UNSUPPORTED, CONTRADICTED}`)
- **Precision:** 0.7353
- **Recall:** 1.0 (Target >= 0.95: ACHIEVED)
- **F1-Score:** 0.8475
- **False Positive Rate (FPR):** 0.2571
- **False Negative Rate (FNR):** 0.0

## Per-Class Metrics
| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| SUPPORTED | 1.0 | 0.85 | 0.9189 | 100 |
| PARTIALLY_SUPPORTED | 0.6667 | 0.4 | 0.5 | 75 |
| UNSUPPORTED | 0.6818 | 1.0 | 0.8108 | 75 |
| CONTRADICTED | 0.6667 | 0.8 | 0.7273 | 50 |
