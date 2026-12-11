from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.comparison import ComparisonMatrixResponse, ComparisonRequest
from app.services.comparison_engine.comparison_service import comparison_service

router = APIRouter()


@router.post(
    "/matrix",
    response_model=ComparisonMatrixResponse,
    summary="Generate side-by-side multi-paper comparison matrix across 14 scientific dimensions",
)
async def generate_comparison_matrix(
    req: ComparisonRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(req.paper_ids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 2 paper IDs are required for comparison.",
        )

    matrix = await comparison_service.generate_matrix(
        db=db, user_id=current_user.id, paper_ids=req.paper_ids
    )
    return matrix


@router.post(
    "/export/csv",
    summary="Export multi-paper comparison matrix as downloadable CSV file",
)
async def export_comparison_csv(
    req: ComparisonRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(req.paper_ids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 2 paper IDs are required for comparison.",
        )

    matrix = await comparison_service.generate_matrix(
        db=db, user_id=current_user.id, paper_ids=req.paper_ids
    )
    csv_content = comparison_service.export_csv(matrix)

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=literature_comparison_matrix.csv"
        },
    )
