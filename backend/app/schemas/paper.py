from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PaperBase(BaseModel):
    title: str
    authors: Optional[str] = ""
    abstract: Optional[str] = ""
    keywords: Optional[str] = ""
    publication_year: Optional[int] = None
    journal: Optional[str] = ""
    conference: Optional[str] = ""
    doi: Optional[str] = ""


class PaperUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    authors: Optional[str] = None
    abstract: Optional[str] = None
    keywords: Optional[str] = None
    publication_year: Optional[int] = None
    journal: Optional[str] = None
    conference: Optional[str] = None
    doi: Optional[str] = None
    structured_content: Optional[str] = None
    ai_analysis: Optional[str] = None


class PaperResponse(PaperBase):
    id: int
    user_id: int
    filename: str
    stored_filename: str
    file_size: int
    page_count: int
    structured_content: Optional[str] = ""
    ai_analysis: Optional[str] = ""
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PaperListResponse(BaseModel):
    items: List[PaperResponse]
    total: int
    page: int
    limit: int
    pages: int


class PaperAnalysisResponse(BaseModel):
    paper_id: int
    title: str
    status: str
    structured_data: Dict[str, Any]


class AIAnalysisReportResponse(BaseModel):
    paper_id: int
    title: str
    status: str
    analysis: Dict[str, Any]
