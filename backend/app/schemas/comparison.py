from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ComparisonRequest(BaseModel):
    paper_ids: List[int] = Field(..., min_items=2, max_items=10)


class MetricScores(BaseModel):
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None


class PaperComparisonColumn(BaseModel):
    paper_id: int
    title: str
    authors: str
    year: Optional[int] = None
    journal: Optional[str] = ""
    doi: Optional[str] = ""

    # 14 Comparison Dimensions
    research_problem: str
    objectives: List[str]
    dataset: str
    algorithm: str
    model: str
    accuracy: str
    precision: str
    recall: str
    f1_score: str
    metrics_numeric: MetricScores
    advantages: List[str]
    limitations: List[str]
    future_work: str
    research_gap: str
    novel_contributions: List[str]


class ComparisonMatrixResponse(BaseModel):
    total_papers: int
    dimensions: List[str]
    papers: List[PaperComparisonColumn]
