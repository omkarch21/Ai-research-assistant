import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.v1.api import api_router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.logging_config import logger

# Initialize database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Production-Ready AI-Powered Research Paper Assistant API with Reusable Structured Prompting Framework",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


# Security Headers Middleware
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


app.add_middleware(SecurityHeadersMiddleware)

# CORS Middleware
origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "https://*.vercel.app",
    "https://*.render.com",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)


@app.on_event("startup")
def startup_event():
    try:
        from sqlalchemy import text
        from app.core.database import engine
        with engine.connect() as conn:
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info(chat_messages)")).fetchall()]
            if cols and "verification_json" not in cols:
                conn.execute(text("ALTER TABLE chat_messages ADD COLUMN verification_json TEXT DEFAULT ''"))
                conn.commit()
    except Exception as e:
        logger.warning(f"Schema migration check warning: {e}")
    try:
        from app.db.seed import seed_database
        seed_database()
    except Exception as e:
        logger.warning(f"Database auto-seed warning: {e}")
    logger.info("Application starting up... Initialized production database tables & security middlewares.")


@app.on_event("shutdown")
def shutdown_event():
    logger.info("Application shutting down...")
