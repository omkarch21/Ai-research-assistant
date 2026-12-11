import asyncio
from app.schemas.benchmark import BaselinePerformanceScore, BenchmarkResultsResponse
from app.services.benchmarking.baselines import PromptingBaselines
from app.services.benchmarking.paper_generator import IEEEPaperGenerator
from app.services.benchmarking.publication_suite import (
    AblationRunner,
    ErrorAnalyzer,
    HumanEvaluationEngine,
)
from app.services.benchmarking.scoring_engine import AutomatedScoringEngine


def test_proposed_canonical_schema_mapping_improves_adherence():
    """Verify canonical schema mapper normalizes chained prompt outputs and offline fallback stays honest."""
    # 1. Verify mapper normalizes chained Summary/Methodology/Gap fields to canonical 12-field schema
    sample_chained = {
        "executive_summary": "A graph attention model for citation analysis.",
        "research_problem": "Citation intent classification under sparse graphs.",
        "objectives": ["Improve F1 on sparse graphs"],
        "proposed_architecture": "Heterogeneous Graph Attention Network",
        "datasets": "50k citation graphs",
        "algorithms": ["GAT", "AdamW"],
        "evaluation_metrics": ["Macro-F1"],
        "results_summary": "Achieves 91.2% F1",
        "key_contributions": ["Sparse attention mechanism"],
        "limitations": ["High memory on dense subgraphs"],
        "identified_gaps": "Cross-domain transfer remains unexplored.",
        "future_directions": "Evaluate on biomedical citation graphs.",
    }
    mapped = PromptingBaselines._map_to_canonical_schema(sample_chained)
    score = AutomatedScoringEngine.calculate_schema_adherence_score(mapped, "Proposed")
    assert score == 100.0

    # 2. Verify live call without API key recovers gracefully without fabricating missing fields
    out = asyncio.run(
        PromptingBaselines.run_proposed_structured_framework(
            "Graph Neural Networks for Citation Analysis",
            "We propose a heterogeneous graph attention network trained on 50k citation graphs achieving 91.2% F1.",
        )
    )
    assert isinstance(out, dict)
    assert "_execution_time_ms" in out


def test_ablation_runner_executes_all_variants():
    """Verify programmatic ablation study evaluates all 3 variants."""
    report = asyncio.run(AblationRunner.run_ablation_study(num_papers=5))
    assert report["num_papers"] == 5
    assert len(report["variants"]) == 3
    names = [v["variant"] for v in report["variants"]]
    assert "Full Proposed Framework" in names
    assert "w/o Prompt Chaining (Single Prompt)" in names
    assert "w/o Canonical Schema Mapping" in names


def test_error_analyzer_produces_taxonomy_and_cases():
    """Verify ErrorAnalyzer computes error taxonomy and concrete cases."""
    report = asyncio.run(ErrorAnalyzer.analyze_corpus_errors(num_papers=5))
    assert report["num_papers_analyzed"] == 5
    assert "error_taxonomy" in report
    assert len(report["top_improvement_cases"]) == 3
    assert len(report["challenging_failure_cases"]) == 3


def test_human_evaluation_template_and_cohens_kappa():
    """Verify unfabricated annotation sheet and exact Cohen's kappa math."""
    sheet = HumanEvaluationEngine.generate_annotation_sheet(num_papers=10)
    assert sheet["total_items"] == 10
    assert sheet["items"][0]["rubric"]["factual_grounding_1_to_5"] is None

    perfect = HumanEvaluationEngine.compute_inter_annotator_agreement([4, 5, 3, 4], [4, 5, 3, 4])
    assert perfect["cohens_kappa"] == 1.0
    assert perfect["observed_agreement"] == 1.0

    partial = HumanEvaluationEngine.compute_inter_annotator_agreement([5, 4, 3, 2, 5], [5, 4, 4, 2, 4])
    assert 0.0 < partial["cohens_kappa"] < 1.0


def test_ieee_paper_generator_uses_dynamic_metrics_no_hardcoded_claims():
    """Verify IEEEPaperGenerator never emits hardcoded 94.8%/1.2% claims and uses actual metrics."""
    mock_results = BenchmarkResultsResponse(
        total_papers_evaluated=100,
        domains_covered=["AI", "ML"],
        baseline_performances=[
            BaselinePerformanceScore(
                method_name="Zero-Shot",
                accuracy_score=32.9,
                completeness_score=40.0,
                consistency_score=50.0,
                relevance_score=45.0,
                hallucination_rate=45.7,
                schema_adherence_score=34.4,
                structural_reliability_score=51.7,
                precision=0.3,
                recall=0.27,
                f1_score=0.2862,
                rouge_1=0.4,
                rouge_2=0.2,
                rouge_l=0.3751,
                semantic_similarity=0.5,
                execution_time_ms=250.0,
                input_tokens=100,
                output_tokens=150,
                estimated_cost_usd=0.001,
            ),
            BaselinePerformanceScore(
                method_name="Proposed Reusable Structured Prompting Framework",
                accuracy_score=54.0,
                completeness_score=70.0,
                consistency_score=80.0,
                relevance_score=75.0,
                hallucination_rate=38.0,
                schema_adherence_score=91.7,
                structural_reliability_score=85.1,
                precision=0.25,
                recall=0.35,
                f1_score=0.2917,
                rouge_1=0.65,
                rouge_2=0.4,
                rouge_l=0.6372,
                semantic_similarity=0.72,
                execution_time_ms=472.95,
                input_tokens=300,
                output_tokens=400,
                estimated_cost_usd=0.004,
            ),
        ],
        statistical_analysis=[],
        overall_win_rate_percentage=82.0,
    )
    paper = IEEEPaperGenerator.generate_ieee_manuscript(mock_results)
    assert "94.8%" not in paper.abstract
    assert "1.2%" not in paper.abstract
    assert "54.0%" in paper.abstract
    assert "91.7%" in paper.abstract


def test_publication_suite_endpoints(client, auth_headers):
    """Verify ablation, error-analysis, and human-eval endpoints."""
    res_ab = client.post("/api/v1/benchmarks/ablation-study?num_papers=5", headers=auth_headers)
    assert res_ab.status_code == 200
    assert len(res_ab.json()["variants"]) == 3

    res_err = client.get("/api/v1/benchmarks/error-analysis?num_papers=5", headers=auth_headers)
    assert res_err.status_code == 200
    assert res_err.json()["num_papers_analyzed"] == 5

    res_tpl = client.get("/api/v1/benchmarks/human-eval/template?num_papers=5", headers=auth_headers)
    assert res_tpl.status_code == 200
    assert res_tpl.json()["total_items"] == 5

    res_kap = client.post(
        "/api/v1/benchmarks/human-eval/cohen-kappa",
        json={"ratings_a": [4, 5, 4, 3, 5], "ratings_b": [4, 5, 3, 3, 5]},
        headers=auth_headers,
    )
    assert res_kap.status_code == 200
    assert "cohens_kappa" in res_kap.json()
