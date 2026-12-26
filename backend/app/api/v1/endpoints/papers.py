import json
from typing import List, Optional
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.paper import Paper
from app.models.user import User
from app.schemas.paper import (
    AIAnalysisReportResponse,
    PaperAnalysisResponse,
    PaperListResponse,
    PaperResponse,
    PaperUpdate,
)
from app.services.paper_service import (
    delete_paper,
    get_paper_by_id,
    get_papers_for_user,
    parse_and_store_paper_content,
    run_ai_analysis_for_paper,
    save_uploaded_paper,
    update_paper_metadata,
)

router = APIRouter()


@router.post(
    "/upload",
    response_model=List[PaperResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload PDF research papers with automatic metadata extraction",
)
def upload_papers(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    saved_papers = []
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{file.filename}' is not a valid PDF document.",
            )

        # Read first 1024 bytes to check magic bytes and prevent zero-byte uploads
        header_bytes = file.file.read(1024)
        if not header_bytes.startswith(b"%PDF"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{file.filename}' failed PDF binary signature validation (missing %PDF header).",
            )

        # Check total file size against MAX_UPLOAD_SIZE_MB
        file.file.seek(0, 2)  # seek to end
        total_size = file.file.tell()
        file.file.seek(0)  # rewind to start

        if total_size > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File '{file.filename}' exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB.",
            )

        saved = save_uploaded_paper(db, current_user, file)
        saved_papers.append(saved)

    return saved_papers


@router.get(
    "",
    response_model=PaperListResponse,
    summary="List uploaded research papers with search, filter, and pagination",
)
def list_papers(
    search: Optional[str] = Query(None, description="Search term for title, author, keyword, DOI"),
    year: Optional[int] = Query(None, description="Filter by publication year"),
    journal: Optional[str] = Query(None, description="Filter by journal or conference"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(12, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    papers, total, total_pages = get_papers_for_user(
        db,
        user_id=current_user.id,
        search=search,
        year=year,
        journal=journal,
        page=page,
        limit=limit,
    )

    return {
        "items": [PaperResponse.model_validate(p) for p in papers],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": total_pages,
    }


@router.get(
    "/{paper_id}",
    response_model=PaperResponse,
    summary="Get single paper details and metadata",
)
def read_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )
    return paper


@router.post(
    "/{paper_id}/parse",
    response_model=PaperAnalysisResponse,
    summary="Run Intelligent PDF Processing Engine to extract sections, figures, and tables into structured JSON",
)
def parse_paper_endpoint(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    structured_data = parse_and_store_paper_content(db, paper)
    return {
        "paper_id": paper.id,
        "title": paper.title,
        "status": "success",
        "structured_data": structured_data,
    }


@router.get(
    "/{paper_id}/parsed",
    response_model=PaperAnalysisResponse,
    summary="Get stored structured JSON section analysis for a paper",
)
def get_parsed_paper_endpoint(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    if not paper.structured_content:
        structured_data = parse_and_store_paper_content(db, paper)
    else:
        try:
            structured_data = json.loads(paper.structured_content)
        except Exception:
            structured_data = parse_and_store_paper_content(db, paper)

    return {
        "paper_id": paper.id,
        "title": paper.title,
        "status": "cached",
        "structured_data": structured_data,
    }


@router.post(
    "/{paper_id}/ai-analyze",
    response_model=AIAnalysisReportResponse,
    summary="Run OpenAI Async AI Analysis Engine to generate 17 structured scientific insights",
)
async def trigger_ai_analysis(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    analysis_data = await run_ai_analysis_for_paper(db, paper)
    return {
        "paper_id": paper.id,
        "title": paper.title,
        "status": "success",
        "analysis": analysis_data,
    }


@router.get(
    "/{paper_id}/ai-analysis",
    response_model=AIAnalysisReportResponse,
    summary="Get stored 17-field AI analysis JSON report",
)
async def get_ai_analysis_report(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    if not paper.ai_analysis:
        analysis_data = await run_ai_analysis_for_paper(db, paper)
    else:
        try:
            analysis_data = json.loads(paper.ai_analysis)
        except Exception:
            analysis_data = await run_ai_analysis_for_paper(db, paper)

    return {
        "paper_id": paper.id,
        "title": paper.title,
        "status": "cached",
        "analysis": analysis_data,
    }


@router.put(
    "/{paper_id}",
    response_model=PaperResponse,
    summary="Rename paper title or update extracted metadata",
)
def update_paper(
    paper_id: int,
    paper_in: PaperUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    updated = update_paper_metadata(db, paper, paper_in)
    return updated


@router.delete(
    "/{paper_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete research paper record and file from disk",
)
def remove_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    delete_paper(db, paper)
    return {"message": "Paper and file deleted successfully."}


@router.get(
    "/{paper_id}/download",
    summary="Stream or download PDF paper file",
)
def download_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    return FileResponse(
        path=paper.file_path,
        filename=paper.filename,
        media_type="application/pdf",
    )


@router.get(
    "/{paper_id}/paragraphs",
    summary="Get paragraph-preserving document extraction with provenance coordinates",
)
def get_paper_paragraphs(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = get_paper_by_id(db, paper_id=paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research paper not found.",
        )

    from app.services.pdf_engine.paragraph_extractor import paragraph_extractor

    extraction = paragraph_extractor.extract_from_stored_paper(paper)
    return extraction.to_dict()
