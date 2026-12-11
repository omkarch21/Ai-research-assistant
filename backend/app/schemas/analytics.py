from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MetricFrequencyItem(BaseModel):
    name: str
    count: int
    percentage: float


class PublicationTrendPoint(BaseModel):
    year: int
    paper_count: int


class DomainDistributionItem(BaseModel):
    domain: str
    count: int
    percentage: float
    color: str


class HeatmapCell(BaseModel):
    category: str
    complexity: str
    count: int


class CitationStatsSchema(BaseModel):
    doi_coverage_percentage: float
    avg_publication_year: float
    estimated_total_citations: int


class AnalyticsDashboardResponse(BaseModel):
    total_papers: int
    processed_papers: int
    research_growth_rate: float  # e.g., 24.5%
    citation_stats: CitationStatsSchema
    domain_distribution: List[DomainDistributionItem]
    top_datasets: List[MetricFrequencyItem]
    top_algorithms: List[MetricFrequencyItem]
    publication_trends: List[PublicationTrendPoint]
    evaluation_metrics: List[MetricFrequencyItem]
    heatmap_matrix: List[HeatmapCell]
