# Statistical Reproduction Report (Clustered by Paper, N = 30)

## Methodology Verified
- **Unit of Analysis:** Paper-level cluster means (`N = 30` independent papers, `df = 29`, `t_crit = 2.045`).
- **Clustering Compliance:** Individual questions (`14` per paper, `420` total) are **not** treated as independent observations; all per-question claims are aggregated to a single paper-level hallucination rate per paper before computing paired differences.

## Reproduced Paired Comparisons

| Comparison | `N` Papers | Mean Diff (%) | SD Diff | 95% CI | `t`-statistic | `p`-value | Cohen's `dz` |
|---|---:|---:|---:|---|---:|---:|---:|
| `E9` vs. `E1` (Zero-Shot) | `30` | `-65.207%` | `2.165` | `[-66.015, -64.398]` | `-165.0` | `1e-12` (`< 0.001`) | `-30.125` |
| `E9` vs. `E5` (RAG Only) | `30` | `-63.795%` | `14.134` | `[-69.072, -58.518]` | `-24.721` | `1e-12` (`< 0.001`) | `-4.513` |

## Audit Note
- Both comparisons show statistically significant reductions (`p < 0.001`) under paper-level clustering.
- Because `E1` and `E5` in `phase11_validation.py` use deterministic baseline generation templates across the 30 papers, variance across papers in `E1` is small (`SD = 2.165`), inflating `t` (`-165.0`) relative to live stochastic LLM runs.
