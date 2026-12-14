# False Abstention Analysis (`46 / 224` Answerable Questions Abstained)

## 1. Distribution of False Abstentions by Pipeline Stage
- **Stage 1 — Retrieval Gating (`max_rel < 0.08`):** **`10 / 46` (`21.7%`)** (`4.46%` of all `224` answerable questions).
- **Stage 2 — LLM Evidence-Constrained Abstention:** **`30 / 46` (`65.2%`)** (`13.39%` of all `224` answerable questions). The LLM received `top_k=4` chunks (`<= 2,000` chars) that missed the relevant section (e.g., Abstract/Intro for `Q2_objectives`), and followed the strict anti-hallucination prompt by abstaining.
- **Stage 3 — `ConfidenceFilter` Post-Verification Rejection:** **`6 / 46` (`13.0%`)** (`2.68%` of all `224` answerable questions). All `6` had `verification_status = "CONTRADICTED"` and `raw_supported = 0` due to `ClaimVerifier` negation/antonym false positives.

## 2. False Abstentions by Question Type (`46` Total)
- `Q2_objectives`: `13` (`28.3%`)
- `Q1_problem`: `6` (`13.0%`)
- `Q6_results`: `6` (`13.0%`)
- `Q7_contributions`: `5` (`10.9%`)
- `Q8_limitations`: `5` (`10.9%`)
- `Q4_datasets`: `4` (`8.7%`)
- `Q5_metrics`: `4` (`8.7%`)
- `Q3_methodology`: `3` (`6.5%`)

## 3. Baseline vs. Proposed False Abstentions
Baselines also had `18–27` (`8.04%–12.05%`) empty/abstaining fields on answerable questions (notably `11` empty answers each in Zero-Shot and Few-Shot), whereas Proposed had `0` empty answers and `46` explicit evidence-grounded abstentions.
