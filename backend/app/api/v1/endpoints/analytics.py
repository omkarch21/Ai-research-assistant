from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.api.v1.endpoints.users import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsDashboardResponse
from app.services.analytics_engine.analytics_service import analytics_service

router = APIRouter()


@router.get(
    "/dashboard",
    response_model=AnalyticsDashboardResponse,
    summary="Fetch real-time literature analytics, domain pie distributions, dataset/algorithm rankings, and publication trends",
)
def get_analytics_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.compute_dashboard_analytics(db=db, user_id=current_user.id)


@router.get(
    "/export",
    summary="Export complete analytics dashboard as downloadable JSON file",
)
def export_analytics_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analytics_data = analytics_service.compute_dashboard_analytics(db=db, user_id=current_user.id)
    json_str = analytics_data.model_dump_json(indent=2)

    return Response(
        content=json_str,
        media_type="application/json",
        headers={
            "Content-Disposition": "attachment; filename=literature_analytics_dashboard.json"
        },
    )
