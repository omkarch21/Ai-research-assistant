import math
from typing import List, Tuple
from app.schemas.benchmark import StatisticalSignificanceSchema


class StatisticalAnalysisEngine:
    """Computes dynamic p-values, 95% confidence intervals, and hypothesis testing without assumptions."""

    @staticmethod
    def _get_t_critical_95(df: int) -> float:
        """Returns approximate two-tailed t critical value for alpha=0.05 given degrees of freedom."""
        t_table = {
            1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
            6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
            12: 2.179, 15: 2.131, 20: 2.086, 25: 2.060, 30: 2.042
        }
        if df <= 0:
            return 1.96
        if df in t_table:
            return t_table[df]
        for threshold in sorted(t_table.keys()):
            if df <= threshold:
                return t_table[threshold]
        return 1.96

    @staticmethod
    def calculate_mean_std_ci(samples: List[float]) -> Tuple[float, float, List[float]]:
        """Calculates sample Mean, Standard Deviation, and 95% Confidence Interval with t-distribution correction."""
        n = len(samples)
        if n == 0:
            return 0.0, 0.0, [0.0, 0.0]
        if n == 1:
            return round(samples[0], 2), 0.0, [round(samples[0], 2), round(samples[0], 2)]

        mean = sum(samples) / n
        variance = sum((x - mean) ** 2 for x in samples) / max(1, n - 1)
        std_dev = math.sqrt(variance)

        # Use t critical value based on degrees of freedom (n - 1)
        df = n - 1
        t_crit = StatisticalAnalysisEngine._get_t_critical_95(df) if df < 30 else 1.96

        margin = t_crit * (std_dev / math.sqrt(n))
        ci_lower = round(max(0.0, mean - margin), 2)
        ci_upper = round(min(100.0, mean + margin), 2)

        return round(mean, 2), round(std_dev, 2), [ci_lower, ci_upper]

    @staticmethod
    def compute_two_sample_t_test(
        proposed_samples: List[float], baseline_samples: List[float]
    ) -> Tuple[float, float, bool]:
        """
        Computes Student's / Welch's t-statistic and two-tailed p-value between proposed method and baseline.
        Returns: (t_statistic, p_value, is_significant_at_p_001)
        """
        n1 = len(proposed_samples)
        n2 = len(baseline_samples)

        if n1 < 2 or n2 < 2:
            return 0.0, 1.0, False

        m1 = sum(proposed_samples) / n1
        m2 = sum(baseline_samples) / n2

        v1 = sum((x - m1) ** 2 for x in proposed_samples) / (n1 - 1)
        v2 = sum((x - m2) ** 2 for x in baseline_samples) / (n2 - 1)

        # Welch's t-test denominator
        se = math.sqrt((v1 / n1) + (v2 / n2))
        if se == 0:
            return 0.0, 1.0, False

        t_stat = (m1 - m2) / se

        # Two-tailed p-value approximation via rational error function
        z = abs(t_stat)
        p_val = math.erfc(z / math.sqrt(2))

        is_significant = p_val < 0.001
        return round(t_stat, 3), round(p_val, 6), is_significant

    @classmethod
    def evaluate_metric_significance(
        cls,
        metric_name: str,
        proposed_samples: List[float],
        baseline_samples: List[float],
    ) -> StatisticalSignificanceSchema:
        """Evaluates statistical significance for a specific metric between Proposed vs Best Baseline."""
        if not proposed_samples or not baseline_samples:
            return StatisticalSignificanceSchema(
                metric_name=metric_name,
                proposed_framework_mean=0.0,
                best_baseline_mean=0.0,
                mean_difference=0.0,
                percentage_improvement=0.0,
                t_statistic=0.0,
                p_value=1.0,
                is_statistically_significant=False,
                confidence_interval_95=[0.0, 0.0],
            )

        m_prop, std_prop, ci_prop = cls.calculate_mean_std_ci(proposed_samples)
        m_base, std_base, ci_base = cls.calculate_mean_std_ci(baseline_samples)

        diff = round(m_prop - m_base, 2)
        pct_imp = round(((m_prop - m_base) / max(0.01, m_base)) * 100, 1)

        t_stat, p_val, is_sig = cls.compute_two_sample_t_test(proposed_samples, baseline_samples)

        return StatisticalSignificanceSchema(
            metric_name=metric_name,
            proposed_framework_mean=m_prop,
            best_baseline_mean=m_base,
            mean_difference=diff,
            percentage_improvement=pct_imp,
            t_statistic=t_stat,
            p_value=p_val,
            is_statistically_significant=is_sig,
            confidence_interval_95=ci_prop,
        )
