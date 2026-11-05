"""
FastAPI Endpoints for Fatigue & Readiness Research.
Prefix: /api/v1/research/fatigue
"""
from datetime import date, timedelta
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, FatigueLog
from app.research.config import pseudonymize_user_id
import app.research.config as rconfig
from app.research.fatigue.banister import (
    calculate_session_load,
    calculate_cognitive_load,
    compute_ewma_metrics,
)
from app.research.fatigue.prescription import (
    prescribe_adaptive_workout,
    SAFETY_DISCLAIMER,
)

router = APIRouter(prefix="/research/fatigue", tags=["Research: Fatigue"])


class FatigueLogRequest(BaseModel):
    session_rpe: float = Field(..., ge=1.0, le=10.0, description="Session RPE 1 to 10")
    duration_minutes: float = Field(..., gt=0.0, description="Duration in minutes")
    heart_rate_avg: Optional[float] = Field(None, description="Average heart rate (bpm)")
    heart_rate_max: Optional[float] = Field(None, description="Max heart rate (bpm)")
    resting_hr: Optional[float] = Field(None, description="Resting heart rate (bpm)")
    is_cognitive: bool = Field(False, description="True if logging cognitive/study load")
    pain_or_illness: bool = Field(False, description="Hard safety override flag")
    notes: Optional[str] = None


@router.get("/state")
async def get_fatigue_state(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieves the user's current CTL, ATL, TSB, ACWR, and readiness state."""
    user_hash = pseudonymize_user_id(current_user.id)
    sixty_days_ago = date.today() - timedelta(days=60)

    # Query last 60 days of physical fatigue logs
    res = await db.execute(
        select(FatigueLog)
        .where(
            FatigueLog.user_id_hash == user_hash,
            FatigueLog.is_cognitive == False,
            FatigueLog.logged_date >= sixty_days_ago
        )
        .order_by(FatigueLog.logged_date.asc())
    )
    logs = res.scalars().all()

    # Aggregate daily loads across past 60 days
    date_to_load = {}
    for l in logs:
        d_str = l.logged_date.isoformat()
        date_to_load[d_str] = date_to_load.get(d_str, 0.0) + l.load_score

    daily_loads = []
    curr = sixty_days_ago
    today = date.today()
    while curr <= today:
        daily_loads.append(date_to_load.get(curr.isoformat(), 0.0))
        curr += timedelta(days=1)

    metrics = compute_ewma_metrics(daily_loads)
    curr_ctl = metrics["ctl"][-1] if metrics["ctl"] else 0.0
    curr_atl = metrics["atl"][-1] if metrics["atl"] else 0.0
    curr_tsb = metrics["tsb"][-1] if metrics["tsb"] else 0.0
    curr_acwr = metrics["acwr"][-1] if metrics["acwr"] else 1.0

    # Recent pain or high RPE
    recent_pain = any(l.pain_or_illness for l in logs[-3:]) if logs else False
    recent_rpe = logs[-1].session_rpe if logs else 5.0

    prescription = prescribe_adaptive_workout(
        fitness_level=current_user.fitness_level or "beginner",
        available_duration=30,
        tsb=curr_tsb,
        acwr=curr_acwr,
        recent_rpe=recent_rpe,
        pain_or_illness=recent_pain,
    )

    return {
        "user_id_hash": user_hash,
        "as_of_date": today.isoformat(),
        "ctl_fitness": curr_ctl,
        "atl_fatigue": curr_atl,
        "tsb_readiness": curr_tsb,
        "acwr": curr_acwr,
        "recent_loads_count": len(logs),
        "history_ctl": metrics["ctl"][-14:],  # Last 14 days for charting
        "history_atl": metrics["atl"][-14:],
        "history_tsb": metrics["tsb"][-14:],
        "prescription": prescription,
        "safety_disclaimer": SAFETY_DISCLAIMER,
        "acwr_literature_note": "ACWR is reported as a descriptive metric; see Lolli et al. (2017) and Impellizzeri et al. (2020) for statistical discussion.",
    }


@router.post("/log")
async def log_session_fatigue(
    req: FatigueLogRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Logs a training session or cognitive session to update the Banister model."""
    user_hash = pseudonymize_user_id(current_user.id)

    if req.is_cognitive:
        load = calculate_cognitive_load(req.duration_minutes, req.session_rpe)
    else:
        load = calculate_session_load(
            duration_minutes=req.duration_minutes,
            rpe=req.session_rpe,
            hr_avg=req.heart_rate_avg,
            hr_max=req.heart_rate_max,
            hr_rest=req.resting_hr,
        )

    log_entry = FatigueLog(
        user_id_hash=user_hash,
        logged_date=date.today(),
        session_rpe=req.session_rpe,
        duration_minutes=req.duration_minutes,
        heart_rate_avg=req.heart_rate_avg,
        heart_rate_max=req.heart_rate_max,
        resting_hr=req.resting_hr,
        load_score=load,
        is_cognitive=req.is_cognitive,
        pain_or_illness=req.pain_or_illness,
        notes=req.notes,
    )
    db.add(log_entry)
    await db.commit()
    await db.refresh(log_entry)

    # Return updated state
    return await get_fatigue_state(current_user=current_user, db=db)
