import sys
from pathlib import Path

# Ensure backend root is on sys.path
backend_dir = str(Path(__file__).resolve().parent.parent)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db, AsyncSessionLocal
from app.services.progression_engine import init_default_achievements
from app.api.routers import (
    auth, users, goals, schedules, quests, progression, habits,
    workouts, achievements, notifications, ai_coach, analytics
)
from app.research.fatigue import fatigue_router
from app.research.bandit import bandit_router
from app.research.adherence import adherence_router
from app.research.gamification import gamification_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables on startup
    await init_db()
    async with AsyncSessionLocal() as session:
        await init_default_achievements(session)
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="LEVELUP — Real-Life Leveling System API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(goals.router, prefix=settings.API_V1_STR)
app.include_router(schedules.router, prefix=settings.API_V1_STR)
app.include_router(quests.router, prefix=settings.API_V1_STR)
app.include_router(progression.router, prefix=settings.API_V1_STR)
app.include_router(habits.router, prefix=settings.API_V1_STR)
app.include_router(workouts.router, prefix=settings.API_V1_STR)
app.include_router(achievements.router, prefix=settings.API_V1_STR)
app.include_router(notifications.router, prefix=settings.API_V1_STR)
app.include_router(ai_coach.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(fatigue_router, prefix=settings.API_V1_STR)
app.include_router(fatigue_router, prefix="/api/v1")
app.include_router(bandit_router, prefix=settings.API_V1_STR)
app.include_router(bandit_router, prefix="/api/v1")
app.include_router(adherence_router, prefix=settings.API_V1_STR)
app.include_router(adherence_router, prefix="/api/v1")
app.include_router(gamification_router, prefix=settings.API_V1_STR)
app.include_router(gamification_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "online", "system": "LEVELUP Engine", "version": "1.0.0"}


@app.get("/")
async def root():
    return {"message": "Welcome to LEVELUP System API. System is active."}
