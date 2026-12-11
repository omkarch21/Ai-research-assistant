from fastapi import APIRouter
from app.api.v1.endpoints import (
    analytics,
    auth,
    benchmarks,
    chat,
    comparison,
    export,
    gaps,
    health,
    papers,
    prompts,
    review,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(papers.router, prefix="/papers", tags=["Papers"])
api_router.include_router(prompts.router, prefix="/prompts", tags=["Structured Prompts"])
api_router.include_router(chat.router, prefix="/chat", tags=["Research Copilot Chat"])
api_router.include_router(comparison.router, prefix="/comparison", tags=["Literature Comparison Engine"])
api_router.include_router(review.router, prefix="/review", tags=["Literature Review Generator"])
api_router.include_router(gaps.router, prefix="/gaps", tags=["Research Gap Detection Engine"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Literature Analytics Dashboard"])
api_router.include_router(benchmarks.router, prefix="/benchmarks", tags=["Scientific Evaluation & Benchmarking Engine"])
api_router.include_router(export.router, prefix="/export", tags=["Universal Multi-Format Export Center"])
api_router.include_router(health.router, tags=["Health"])
