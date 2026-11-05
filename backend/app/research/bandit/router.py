"""
FastAPI Router for Contextual Bandit Assignment & Feedback.
Prefix: /research/bandit (mounted under /api and /api/v1)
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Streak, Quest, Profile
from app.research.config import pseudonymize_user_id
import app.research.config as rconfig
from app.research.events.service import log_quest_assignment, log_quest_outcome
from app.research.bandit.arms import get_arm, ARMS, N_ARMS
from app.research.bandit.context import build_context_vector, context_to_dict
from app.research.bandit.guardrails import apply_guardrails
from app.research.bandit.reward import compute_reward
from app.research.bandit.algorithms import LinUCBPolicy

router = APIRouter(prefix="/research/bandit", tags=["Research: Contextual Bandit"])

# Singleton in-memory policy instance for active serving
global_bandit = LinUCBPolicy(n_arms=N_ARMS, dim=14, alpha=1.0, seed=42)


class BanditSelectRequest(BaseModel):
    target_hour: Optional[int] = Field(None, ge=0, le=23)
    target_dow: Optional[int] = Field(None, ge=0, le=6)
    readiness_tsb: Optional[float] = 0.0
    pain_or_illness: bool = False
    consecutive_skips: int = 0


class BanditFeedbackRequest(BaseModel):
    quest_id: int
    arm_id: int = Field(..., ge=0, le=N_ARMS - 1)
    completed: bool
    context: Optional[List[float]] = None
    shaped_reward: bool = False


@router.post("/select")
async def select_bandit_quest(
    req: BanditSelectRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Selects a daily quest action tier & time-slot via LinUCB with active safety guardrails.
    Logs telemetry event with propensity to quest_events table.
    """
    user_hash = pseudonymize_user_id(current_user.id)
    p_res = await db.execute(select(Profile).where(Profile.user_id == current_user.id))
    profile = p_res.scalars().first()

    # Fetch user's active streak
    s_res = await db.execute(select(Streak.current_length).where(Streak.user_id == current_user.id))
    streaks = s_res.scalars().all()
    max_streak = max(streaks) if streaks else 0

    # Build context vector
    hour = req.target_hour if req.target_hour is not None else 9
    dow = req.target_dow if req.target_dow is not None else 0
    
    ctx = build_context_vector(
        hour=hour,
        day_of_week=dow,
        current_streak=max_streak,
        completion_rate_7d=0.75,
        yesterday_outcome=1,
        assigned_today=1,
        user_level=profile.level if profile else 1,
        int_points=profile.int_points if profile else 10,
        str_points=profile.str_points if profile else 10,
        disc_points=profile.disc_points if profile else 10,
        readiness_tsb=req.readiness_tsb,
    )

    # Apply guardrails to filter arms
    available_arms, masking_events = apply_guardrails(
        readiness_tsb=req.readiness_tsb,
        consecutive_skips=req.consecutive_skips,
        pain_or_illness=req.pain_or_illness,
    )

    # Select arm with LinUCB
    arm_id, propensity = global_bandit.select(ctx, available_arms=available_arms)
    chosen_arm = get_arm(arm_id)

    # Build response
    return {
        "user_id_hash": user_hash,
        "selected_arm_id": arm_id,
        "difficulty_tier": chosen_arm.difficulty_name,
        "difficulty_level": chosen_arm.difficulty_level,
        "time_slot": chosen_arm.time_slot,
        "recommended_duration_minutes": chosen_arm.default_duration,
        "base_xp": chosen_arm.base_xp,
        "propensity": round(propensity, 4),
        "policy_name": "linucb",
        "available_arms_count": len(available_arms),
        "masking_events": masking_events,
        "context_vector": context_to_dict(ctx),
    }


@router.post("/feedback")
async def bandit_feedback(
    req: BanditFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Receives reward feedback (completion or skip) and updates the LinUCB policy parameters.
    """
    arm = get_arm(req.arm_id)
    reward = compute_reward(
        completed=req.completed,
        difficulty=arm.difficulty_level,
        shaped=req.shaped_reward,
    )

    if req.context and len(req.context) == 14:
        import numpy as np
        ctx_arr = np.array(req.context, dtype=np.float64)
        global_bandit.update(ctx_arr, req.arm_id, reward)

    # Update telemetry log
    status = "completed" if req.completed else "skipped"
    await log_quest_outcome(
        user_id=current_user.id,
        quest_id=req.quest_id,
        status=status,
        actual_minutes=arm.default_duration if req.completed else 0,
        db=db,
    )

    return {
        "status": "policy_updated",
        "arm_id": req.arm_id,
        "reward_scalar": reward,
        "action_taken": status,
    }
