from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CitationSource(BaseModel):
    section: str
    page: Optional[int] = 1
    excerpt: str
    relevance_score: Optional[float] = None


class VerifiedClaim(BaseModel):
    claim: str
    status: Literal["SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED"]
    evidence_excerpt: str = ""
    section: str = ""
    page: Optional[int] = None
    match_score: float = 0.0


class VerifiedAnswerPayload(BaseModel):
    question: str
    generated_answer: str
    claims: List[VerifiedClaim] = Field(default_factory=list)
    supporting_evidence: List[str] = Field(default_factory=list)
    citation: List[CitationSource] = Field(default_factory=list)
    verification_status: Literal["SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED"]
    evidence_coverage: float = 0.0
    warnings: List[str] = Field(default_factory=list)
    abstention_status: bool = False


class ChatSessionCreate(BaseModel):
    paper_id: int
    title: Optional[str] = None


class ChatSessionResponse(BaseModel):
    id: int
    user_id: int
    paper_id: int
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1)
    depth: Optional[str] = Field(
        "auto",
        description="Answer depth mode: 'auto' | 'quick' | 'standard' | 'deep' | 'methodology' | 'experimental' | 'critique'",
    )


class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    citations: Optional[List[CitationSource]] = Field(default_factory=list)
    verification: Optional[VerifiedAnswerPayload] = None
    created_at: datetime

    class Config:
        from_attributes = True
