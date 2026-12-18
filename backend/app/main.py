import logging
import sys
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

# Ensure backend root is on sys.path
backend_dir = str(Path(__file__).resolve().parent.parent)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import init_db, AsyncSessionLocal, get_db
from app.services.progression_engine import init_default_achievements
from app.api.routers import (
    auth, users, goals, schedules, quests, progression, habits,
    workouts, achievements, notifications, ai_coach, analytics, app_meta
)
from app.research.fatigue import fatigue_router
from app.research.bandit import bandit_router
from app.research.adherence import adherence_router
from app.research.gamification import gamification_router

# Configure structured logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='{"ts":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("levelup.api")

# Optional Sentry initialization when SENTRY_DSN is configured
if settings.SENTRY_DSN:
    try:
        import sentry_sdk  # type: ignore
        sentry_sdk.init(dsn=settings.SENTRY_DSN, environment=settings.ENVIRONMENT, traces_sample_rate=0.1)
        logger.info("Sentry monitoring initialized.")
    except ImportError:
        logger.warning("SENTRY_DSN is set but sentry-sdk is not installed.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables on startup
    await init_db()
    async with AsyncSessionLocal() as session:
        await init_default_achievements(session)
    yield


show_docs = not settings.is_production or settings.DEBUG

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="LEVELUP — Real-Life Leveling System API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if show_docs else None,
    redoc_url="/redoc" if show_docs else None,
    openapi_url="/openapi.json" if show_docs else None,
)


@app.middleware("http")
async def security_and_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled exception request_id=%s method=%s path=%s", request_id, request.method, request.url.path)
        if settings.is_production and not settings.DEBUG:
            return JSONResponse(status_code=500, content={"detail": "Internal server error", "request_id": request_id})
        raise

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    logger.info(
        "request_id=%s method=%s path=%s status=%s duration_ms=%s",
        request_id, request.method, request.url.path, response.status_code, duration_ms
    )
    return response


# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)

# Register API Routers under both /api (backward compatible) and /api/v1 (versioned for mobile clients)
api_routers = [
    auth.router,
    users.router,
    goals.router,
    schedules.router,
    quests.router,
    progression.router,
    habits.router,
    workouts.router,
    achievements.router,
    notifications.router,
    ai_coach.router,
    analytics.router,
    fatigue_router,
    bandit_router,
    adherence_router,
    gamification_router,
]

for r in api_routers:
    app.include_router(r, prefix=settings.API_V1_STR)
    app.include_router(r, prefix=settings.API_V1_VERSIONED_STR)

app.include_router(app_meta.router)


@app.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        logger.exception("Health check database ping failed")
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "database": "unreachable", "version": settings.APP_VERSION},
        )
    return {
        "status": "online",
        "system": "LEVELUP Engine",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database": db_status,
    }


@app.get("/")
async def root():
    return {"message": "Welcome to LEVELUP System API. System is active.", "version": settings.APP_VERSION}
