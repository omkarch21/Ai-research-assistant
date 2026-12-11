import time
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.database import get_db

router = APIRouter()
START_TIME = time.time()


@router.get("/health", summary="Production health check endpoint verifying database connectivity and service uptime")
def health_check(db: Session = Depends(get_db)):
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    uptime_seconds = round(time.time() - START_TIME, 2)

    return {
        "status": "online" if db_status == "healthy" else "degraded",
        "service": "AI-Powered Research Paper Assistant API",
        "version": "1.0.0",
        "uptime_seconds": uptime_seconds,
        "database": db_status,
    }
