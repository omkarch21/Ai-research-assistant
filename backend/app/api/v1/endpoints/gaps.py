from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.gaps import GapAnalysisRequest, GapAnalysisResponse
from app.services.gap_engine.gap_service import gap_service

router = APIRouter()


@router.post(
    "/analyze",
    response_model=GapAnalysisResponse,
    summary="Automatically detect research gaps, weaknesses, thesis topics, and publication opportunities in structured JSON",
)
async def analyze_research_gaps(
    req: GapAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(req.paper_ids) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 1 research paper ID is required.",
        )

    res = await gap_service.analyze_gaps(
        db=db, user_id=current_user.id, paper_ids=req.paper_ids
    )
    return res


@router.post(
    "/export",
    summary="Export research gap analysis report as JSON file",
)
async def export_gap_analysis(
    req: GapAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await gap_service.analyze_gaps(
        db=db, user_id=current_user.id, paper_ids=req.paper_ids
    )

    json_str = res.model_dump_json(indent=2)
    return Response(
        content=json_str,
        media_type="application/json",
        headers={
            "Content-Disposition": "attachment; filename=research_gap_analysis.json"
        },
    )
