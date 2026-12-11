from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class BenchmarkRunRequest(BaseModel):
    paper_ids: Optional[List[int]] = Field(default_factory=list)
    num_papers: Optional[int] = Field(100, description="Number of benchmark papers to evaluate (up to 100)")
    repetitions_per_paper: Optional[int] = Field(3, description="Multi-run repetitions for consistency analysis")


class BaselinePerformanceScore(BaseModel):
    method_name: str
    accuracy_score: float
    completeness_score: float
    consistency_score: float
    relevance_score: float
    hallucination_rate: float
    schema_adherence_score: float
    structural_reliability_score: float
    precision: float
    recall: float
    f1_score: float
    rouge_1: float
    rouge_2: float
    rouge_l: float
    semantic_similarity: float
    execution_time_ms: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float


class StatisticalSignificanceSchema(BaseModel):
    metric_name: str
    proposed_framework_mean: float
    best_baseline_mean: float
    mean_difference: float
    percentage_improvement: float
    t_statistic: float
    p_value: float
    is_statistically_significant: bool
    confidence_interval_95: List[float]


class BenchmarkResultsResponse(BaseModel):
    total_papers_evaluated: int
    domains_covered: List[str]
    baseline_performances: List[BaselinePerformanceScore]
    statistical_analysis: List[StatisticalSignificanceSchema]
    overall_win_rate_percentage: float


class IEEEPaperResponse(BaseModel):
    title: str
    authors: str
    abstract: str
    latex_code: str
    sections: Dict[str, str]
    ieee_table_latex: str
