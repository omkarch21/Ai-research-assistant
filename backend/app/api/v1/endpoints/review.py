from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.review import LiteratureReviewRequest, LiteratureReviewResponse
from app.services.review_generator.review_service import review_service

router = APIRouter()


@router.post(
    "/generate",
    response_model=LiteratureReviewResponse,
    summary="Generate 8-section publication-quality Literature Review with IEEE/APA/BibTeX/MLA citation formatting",
)
async def generate_literature_review(
    req: LiteratureReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(req.paper_ids) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 1 research paper ID is required.",
        )

    review = await review_service.generate_review(
        db=db,
        user_id=current_user.id,
        paper_ids=req.paper_ids,
        citation_style=req.citation_style,
    )
    return review


@router.post(
    "/export/docx",
    summary="Export Literature Review manuscript as publication-quality Word (.docx) file",
)
async def export_review_docx(
    req: LiteratureReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    review = await review_service.generate_review(
        db=db,
        user_id=current_user.id,
        paper_ids=req.paper_ids,
        citation_style=req.citation_style,
    )
    docx_bytes = review_service.generate_docx_stream(review)

    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename=literature_review_{req.citation_style.lower()}.docx"
        },
    )


@router.post(
    "/export/markdown",
    summary="Export Literature Review manuscript as formatted Markdown (.md) file",
)
async def export_review_markdown(
    req: LiteratureReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    review = await review_service.generate_review(
        db=db,
        user_id=current_user.id,
        paper_ids=req.paper_ids,
        citation_style=req.citation_style,
    )

    md_lines = [
        f"# {review.title}",
        f"_*Formatted in {review.citation_style} Citation Standard • {review.total_papers} Papers Reviewed*_\n",
    ]

    for sec_name, sec_content in review.sections.items():
        md_lines.append(f"## {sec_name}")
        md_lines.append(f"{sec_content}\n")

    md_content = "\n".join(md_lines)

    return Response(
        content=md_content,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f"attachment; filename=literature_review_{req.citation_style.lower()}.md"
        },
    )
