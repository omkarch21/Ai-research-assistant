# Publication Readiness Checklist

- [x] **Git Checkpoint & Branch:** `phase11-validation` branched from `6c32e2e`, latest Phase 11 commit `f8aabef`.
- [x] **Original Benchmark Data Preserved:** `dataset.json`, `benchmark_results.csv`, `benchmark_results.json` unmodified.
- [x] **Unified Evaluation Protocol:** Raw (`0.49%`) and final (`0.0%`) claim-level rates reported separately.
- [x] **Verifier Independently Audited:** `300`-dev (`96.15%` prec, `100.0%` rec) and `120`-unseen (`100.0%` prec, `91.67%` rec) with 5 false negatives documented.
- [x] **Clustered Statistical Tests Verified:** `N = 30` paper-level clusters (`df = 29`), CIs, `t`-stats, `p`-values, and Cohen's `dz` reproduced.
- [x] **Zero Data Leakage:** `0` title overlap between `100`-paper corpus and `30`-paper held-out set; no tuning on `120`-claim unseen test set.
- [ ] **Optional Pre-Journal Additions:** Live Gemini `N = 30` `E1`–`E9` run (requires paid tier quota) and 2-annotator human Cohen's kappa study.
