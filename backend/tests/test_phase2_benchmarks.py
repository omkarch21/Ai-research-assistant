import pytest
from app.services.benchmarking.scoring_engine import AutomatedScoringEngine
from app.services.benchmarking.stats_engine import StatisticalAnalysisEngine

def test_identical_outputs_produce_identical_scores_regardless_of_method():
    """Confirms that method multipliers and biases have been completely eliminated."""
    sample_output = {
        "executive_summary": "Proposed neural network architecture for literature mining.",
        "research_problem": "Lack of structured literature synthesis tools.",
        "objectives": ["Develop framework", "Evaluate on benchmarks"],
        "methodology": "Graph neural networks and structured attention mechanism.",
        "dataset_analysis": "Evaluated on 100 research papers.",
        "algorithms_used": ["GNN", "AdamW Optimizer"],
        "evaluation_metrics": ["F1", "Accuracy", "ROUGE-L"],
        "results": "Achieved superior performance across all benchmarks.",
        "advantages": ["Structured output", "High consistency"],
        "limitations": ["Requires GPU for large scale processing"],
        "research_gap": "Limited exploration in non-English texts",
        "future_scope": "Multilingual extension",
    }
    sample_ground_truth = {
        "summary": "Neural network architecture for literature mining and synthesis.",
        "methodology": "Graph neural networks with structured attention.",
        "dataset_used": "100 research papers.",
        "evaluation_metrics": "F1, Accuracy, ROUGE-L.",
    }

    scores_proposed = AutomatedScoringEngine.compute_all_scores(
        sample_output, sample_ground_truth, "Proposed Reusable Structured Prompting Framework"
    )
    scores_cot = AutomatedScoringEngine.compute_all_scores(
        sample_output, sample_ground_truth, "Chain-of-Thought"
    )
    scores_zero_shot = AutomatedScoringEngine.compute_all_scores(
        sample_output, sample_ground_truth, "Zero-Shot"
    )

    # Identical inputs MUST yield identical scores
    assert scores_proposed["accuracy_score"] == scores_cot["accuracy_score"]
    assert scores_proposed["accuracy_score"] == scores_zero_shot["accuracy_score"]
    assert scores_proposed["schema_adherence_score"] == scores_cot["schema_adherence_score"]
    assert scores_proposed["structural_reliability_score"] == scores_cot["structural_reliability_score"]
    assert scores_proposed["hallucination_rate"] == scores_cot["hallucination_rate"]

def test_schema_adherence_honestly_reflects_missing_fields():
    """Confirms that 'or True' bias is gone and schema adherence accurately counts missing fields."""
    partial_output = {
        "executive_summary": "Brief summary",
        "research_problem": "Problem statement",
        # missing all other 10 required fields
    }
    # 2 out of 12 fields = 16.67%
    score_prop = AutomatedScoringEngine.calculate_schema_adherence_score(
        partial_output, "Proposed Reusable Structured Prompting Framework"
    )
    score_basic = AutomatedScoringEngine.calculate_schema_adherence_score(
        partial_output, "Basic"
    )

    assert score_prop < 20.0, f"Score should not be 100%, got {score_prop}%"
    assert score_prop == score_basic, "Both methods must score identically"

def test_rouge_and_ngram_metrics():
    """Verifies that ROUGE-L and N-gram metrics compute accurate LCS and multiset overlap."""
    hyp = "the cat sat on the mat"
    ref = "the cat sat on the mat"

    prec, rec, f1 = AutomatedScoringEngine.calculate_ngram_metrics(hyp, ref)
    r1, r2, rl = AutomatedScoringEngine.calculate_rouge_scores(hyp, ref)

    assert prec == 1.0
    assert rec == 1.0
    assert f1 == 1.0
    assert r1 == 1.0
    assert r2 == 1.0
    assert rl == 1.0

def test_stats_engine_ci_and_significance():
    """Verifies that statistical engine computes t-statistic, CI, and respects guards for sample sizes."""
    # Empty inputs guard
    stat_empty = StatisticalAnalysisEngine.evaluate_metric_significance("test", [], [])
    assert stat_empty.is_statistically_significant is False
    assert stat_empty.p_value == 1.0

    # Normal sample inputs
    samples_a = [90.0, 92.0, 91.5, 93.0, 92.5]
    samples_b = [70.0, 71.5, 69.0, 72.0, 70.5]
    stat = StatisticalAnalysisEngine.evaluate_metric_significance("accuracy", samples_a, samples_b)
    assert stat.mean_difference > 20.0
    assert stat.is_statistically_significant is True
    assert stat.p_value < 0.001
    assert len(stat.confidence_interval_95) == 2
    assert stat.confidence_interval_95[0] < stat.confidence_interval_95[1]
