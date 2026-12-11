from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.export import ExportRequest
from app.services.export_engine.export_service import export_service

router = APIRouter()


@router.post(
    "/single",
    summary="Export a single research paper in PDF, DOCX, Markdown, CSV, JSON, BibTeX, or RIS format",
)
def export_single_paper(
    req: ExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(req.paper_ids) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Paper ID is required.",
        )

    file_bytes, media_type, filename = export_service.export_papers(
        db=db, user_id=current_user.id, req=req
    )

    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.post(
    "/batch",
    summary="Batch export multiple research papers in PDF, DOCX, Markdown, CSV, JSON, BibTeX, or RIS format",
)
def export_batch_papers(
    req: ExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(req.paper_ids) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 1 paper ID is required for batch export.",
        )

    file_bytes, media_type, filename = export_service.export_papers(
        db=db, user_id=current_user.id, req=req
    )

    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
