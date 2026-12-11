from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LiteratureReviewRequest(BaseModel):
    paper_ids: List[int] = Field(..., min_items=1, max_items=10)
    citation_style: str = Field("IEEE", description="IEEE | APA | BibTeX | MLA")
    custom_title: Optional[str] = None


class ReviewSectionSchema(BaseModel):
    title: str
    content: str


class FormattedCitationSchema(BaseModel):
    paper_id: int
    paper_title: str
    formatted_reference: str


class LiteratureReviewResponse(BaseModel):
    title: str
    citation_style: str
    total_papers: int
    sections: Dict[str, str]
    references: List[FormattedCitationSchema]
