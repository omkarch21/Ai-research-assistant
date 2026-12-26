from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CitationSource(BaseModel):
    section: str
    page: Optional[int] = 1
    excerpt: str
    relevance_score: Optional[float] = None
    paragraph_id: Optional[str] = None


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


class AttributionEvidenceItem(BaseModel):
    rank: int
    paragraph_id: str
    prompt_alias: Optional[str] = None
    document_id: int
    document_version: str
    document_order: int
    original_text: str
    section_title: Optional[str] = None
    page_number: Optional[int] = None
    page_range: Optional[List[int]] = None
    bboxes: List[Dict[str, Any]] = Field(default_factory=list)
    has_exact_coordinates: bool = False


class InvalidCitationItem(BaseModel):
    raw_id: str
    reason: str


class AttributionResponseDetails(BaseModel):
    selected_mode: str
    model_id: str
    candidate_paragraphs: int
    selected_evidence_paragraphs: int
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    retrieval_latency_ms: float = 0.0
    generation_latency_ms: float = 0.0
    total_response_ms: float = 0.0


class AttributionPayload(BaseModel):
    mode: Literal["quality", "efficient", "legacy"]
    methodology_label: str
    document_version: str = ""
    model_id: str = ""
    parse_status: str = ""
    provenance_status: str = ""
    evidence_availability: str = ""
    provenance_notice: str = ""
    independently_verified_factual_support: bool = False
    evidence_selected_by_model: bool = False
    evidence_items: List[AttributionEvidenceItem] = Field(default_factory=list)
    invalid_citations: List[InvalidCitationItem] = Field(default_factory=list)
    empty_candidate_pool: bool = False
    ocr_required: bool = False
    warnings: List[str] = Field(default_factory=list)
    budget_status: Dict[str, Any] = Field(default_factory=dict)
    response_details: AttributionResponseDetails


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1)
    depth: Optional[str] = Field(
        "auto",
        description="Answer depth mode (Legacy Verified Mode): 'auto' | 'quick' | 'standard' | 'deep' | 'methodology' | 'experimental' | 'critique'",
    )
    mode: Optional[Literal["quality", "efficient", "legacy"]] = Field(
        None,
        description="Attribution mode: 'quality' (C3) | 'efficient' (C2) | 'legacy' (default when omitted)",
    )


class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    mode: Optional[str] = "legacy"
    citations: Optional[List[CitationSource]] = Field(default_factory=list)
    verification: Optional[VerifiedAnswerPayload] = None
    attribution: Optional[AttributionPayload] = None
    created_at: datetime

    class Config:
        from_attributes = True
