from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class GapAnalysisRequest(BaseModel):
    paper_ids: List[int] = Field(..., min_items=1, max_items=10)


class SeverityScores(BaseModel):
    scalability_gap: float = Field(..., description="0-100 severity score")
    generalizability_gap: float = Field(..., description="0-100 severity score")
    dataset_diversity_gap: float = Field(..., description="0-100 severity score")
    algorithmic_complexity_gap: float = Field(..., description="0-100 severity score")
    theoretical_rigor_gap: float = Field(..., description="0-100 severity score")


class ThesisTopicIdea(BaseModel):
    title: str
    target_degree: str  # "Masters" | "PhD"
    problem_statement: str
    proposed_methodology: str
    expected_impact: str


class PublicationIdea(BaseModel):
    proposed_title: str
    target_venue: str  # e.g., "IEEE TPAMI", "NeurIPS", "ACL", "CVPR"
    key_novelty: str
    experimental_setup: str


class GapAnalysisResponse(BaseModel):
    total_papers_analyzed: int
    analyzed_paper_titles: List[str]
    severity_scores: SeverityScores
    missing_work: List[str]
    weaknesses: List[str]
    unsolved_problems: List[str]
    research_opportunities: List[str]
    future_directions: List[str]
    potential_thesis_topics: List[ThesisTopicIdea]
    potential_publications: List[PublicationIdea]
