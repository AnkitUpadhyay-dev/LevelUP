"""
FastAPI Router for Gamification Dynamics and Progression Curves.
Prefix: /research/gamification (mounted under /api and /api/v1)
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Profile
from app.research.config import pseudonymize_user_id
import app.research.config as rconfig
from app.research.gamification.curves import GLOBAL_CURVES, TOTAL_TARGET_XP, MAX_LEVEL

router = APIRouter(prefix="/research/gamification", tags=["Research: Gamification Dynamics"])


class CurvePoint(BaseModel):
    level: int
    polynomial_step: int
    polynomial_cum: int
    linear_step: int
    linear_cum: int
    exponential_step: int
    exponential_cum: int
    sigmoid_step: int
    sigmoid_cum: int
    flat_step: int
    flat_cum: int


class CurvesComparisonResponse(BaseModel):
    max_level: int
    normalized_target_cumulative_xp: int
    curves: List[CurvePoint]
    research_metadata: Dict[str, Any]


@router.get("/curves", response_model=CurvesComparisonResponse)
async def get_progression_curves():
    """
    Returns normalized progression curve benchmarks for all 5 architectures.
    All curves reach identical cumulative XP at Level 50.
    """
    df = GLOBAL_CURVES.to_dataframe()
    points = []
    for _, row in df.iterrows():
        points.append(
            CurvePoint(
                level=int(row["level"]),
                polynomial_step=int(row["polynomial_step"]),
                polynomial_cum=int(row["polynomial_cumulative"]),
                linear_step=int(row["linear_step"]),
                linear_cum=int(row["linear_cumulative"]),
                exponential_step=int(row["exponential_step"]),
                exponential_cum=int(row["exponential_cumulative"]),
                sigmoid_step=int(row["sigmoid_step"]),
                sigmoid_cum=int(row["sigmoid_cumulative"]),
                flat_step=int(row["flat_step"]),
                flat_cum=int(row["flat_cumulative"]),
            )
        )

    return CurvesComparisonResponse(
        max_level=MAX_LEVEL,
        normalized_target_cumulative_xp=TOTAL_TARGET_XP,
        curves=points,
        research_metadata={
            "formula_polynomial": "floor(100 * L^1.5) [LevelUP Default]",
            "formula_linear": "a * L",
            "formula_exponential": "a * 1.085^L",
            "formula_sigmoid": "a / (1 + exp(-0.16*(L-25))) + b0",
            "formula_flat": "Uniform XP step per level",
            "research_enabled": rconfig.RESEARCH_ENABLED,
        },
    )


@router.get("/user-progression-state")
async def get_user_progression_state(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Compares the user's current progress against all 5 curve architectures.
    """
    p_res = await db.execute(select(Profile).where(Profile.user_id == current_user.id))
    profile = p_res.scalars().first()
    total_xp = float(profile.total_xp) if profile and profile.total_xp else 0.0

    comparisons = {}
    for name in ["polynomial", "linear", "exponential", "sigmoid", "flat"]:
        lvl, xp_in, req, frac = GLOBAL_CURVES.get_level_state(name, total_xp)
        comparisons[name] = {
            "virtual_level": lvl,
            "xp_in_level": xp_in,
            "xp_needed": req,
            "progress_fraction": round(frac, 4),
        }

    return {
        "user_id_hash": pseudonymize_user_id(current_user.id),
        "actual_total_xp": total_xp,
        "comparisons": comparisons,
    }
