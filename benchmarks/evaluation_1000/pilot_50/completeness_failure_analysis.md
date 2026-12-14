# Completeness Failure Analysis (`28` Papers, `224` Answerable Questions)

## 1. Pipeline Stage-by-Stage Attrition
Out of `224` answerable questions (`Q1–Q8` × `28` papers):
- **Answered (`abstained = False`):** `178` (`79.46%`)
- **Abstained / Rejected (`abstained = True`):** `46` (`20.54%`)

| Rejection Stage | Count | % of Abstentions | Trigger Condition |
|---|---:|---:|---|
| **Stage 1: Early Retrieval Gate** | `10` | `21.7%` | `max_rel < ConfidenceFilter.MIN_RETRIEVAL_SCORE (0.08)` |
| **Stage 2: LLM Evidence-Constrained Abstention** | `30` | `65.2%` | Retrieved `top_k=4` chunks lacked explicit answer; LLM returned `UNAVAILABLE_INFO_RESPONSE` |
| **Stage 3: Post-Verification `ConfidenceFilter`** | `6` | `13.0%` | All `6` had `verification_status = "CONTRADICTED"` (`raw_supported = 0`, `raw_contradicted = 1–2`) |

## 2. Abstention Breakdown by Question Category (`46` Total)
- `Q2_objectives`: **`13`** (highest — `"objectives"` rarely appears verbatim in body chunks; `top_k=4` often misses Abstract/Intro)
- `Q1_problem`: **`6`**
- `Q6_results`: **`6`**
- `Q7_contributions`: **`5`**
- `Q8_limitations`: **`5`**
- `Q4_datasets`: **`4`**
- `Q5_metrics`: **`4`**
- `Q3_methodology`: **`3`**

## 3. Abstention Breakdown by CS Subdomain
- `Machine Learning` (`8` papers, `64` Qs): `12` abstentions (`81.25%` completeness)
- `Artificial Intelligence` (`8` papers, `64` Qs): `10` abstentions (`84.38%` completeness)
- `Data Science` (`7` papers, `56` Qs): `11` abstentions (`80.36%` completeness)
- `Software Engineering` (`3` papers, `24` Qs): `4` abstentions (`83.33%` completeness)
- `Cyber Security` (`2` papers, `16` Qs): `9` abstentions (`43.75%` completeness)

## 4. Retention of Supported Claims When Other Claims Fail
- Verified in `ConfidenceFilter.evaluate_and_filter`: when an answer has `supported > 0` alongside `unsupported` or `contradicted` claims, `ConfidenceFilter` **already retains** supported claims in `filtered_answer` (`verification_status = "PARTIALLY_SUPPORTED"`).
- Partial-answer retention fails **only** when `supported == 0` and `contradicted > 0` (all `6` Stage-3 rejections: e.g., paper `53` `Q6_results` had `1` `PARTIALLY_SUPPORTED` + `1` `CONTRADICTED`, `score = 0.4346`, rejected entirely).
