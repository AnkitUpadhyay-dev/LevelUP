"""
FastAPI Router for Adherence and Relapse Risk Prediction & JITAI Interventions.
Prefix: /research/adherence (mounted under /api and /api/v1)
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import numpy as np
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Streak, Quest, Profile
from app.research.config import pseudonymize_user_id
import app.research.config as rconfig
from app.research.adherence.features import (
    DailyUserRecord,
    build_realtime_feature_vector,
    FEATURE_COLUMNS,
)
from app.research.adherence.jitai import JITAIEngine, JITAIDecision, InterventionType

router = APIRouter(prefix="/research/adherence", tags=["Research: Adherence & Relapse"])

# Singleton JITAI engine
global_jitai_engine = JITAIEngine(
    moderate_risk_threshold=0.35,
    high_risk_threshold=0.60,
    severe_risk_threshold=0.80,
    max_nudges_per_week=2,
)


class RiskResponse(BaseModel):
    user_id_hash: str
    risk_score: float
    risk_level: str
    top_factors: List[str]
    suggested_intervention: str
    rationale: str
    nudge_suppressed_by_budget: bool
    research_metadata: Dict[str, Any]


@router.get("/risk", response_model=RiskResponse)
async def get_adherence_risk(
    tomorrow_dow: Optional[int] = None,
    tomorrow_planned_load: float = 30.0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Evaluates real-time adherence and streak-break risk for tomorrow.
    Generates causal non-leaking features from user history and prescribes JITAI action.
    """
    user_hash = pseudonymize_user_id(current_user.id)

    # Fetch active streak
    s_res = await db.execute(select(Streak.current_length).where(Streak.user_id == current_user.id))
    cur_streak = s_res.scalar() or 0

    # Fetch recent quests for the user (last 14 days)
    q_res = await db.execute(
        select(Quest)
        .where(Quest.user_id == current_user.id)
        .order_by(Quest.created_at.desc())
        .limit(50)
    )
    quests = q_res.scalars().all()

    # Determine day-of-week for tomorrow if not provided
    if tomorrow_dow is None:
        tomorrow_dow = int((datetime.now(timezone.utc).weekday() + 1) % 7)

    # Build daily aggregated records
    now_day = int(datetime.now(timezone.utc).timestamp() // 86400)
    # Aggregate quests by day offset
    day_map: Dict[int, Dict[str, Any]] = {}
    for q in quests:
        q_day = int(q.created_at.timestamp() // 86400) if q.created_at else now_day
        if q_day not in day_map:
            day_map[q_day] = {
                "assigned": 0,
                "completed": 0,
                "skipped": 0,
                "est": 0.0,
                "act": 0.0,
                "xp": 0.0,
            }
        day_map[q_day]["assigned"] += 1
        if q.is_completed:
            day_map[q_day]["completed"] += 1
            day_map[q_day]["xp"] += float(getattr(q, "xp_reward", 50.0) or 50.0)
        day_map[q_day]["est"] += 30.0
        day_map[q_day]["act"] += 30.0 if q.is_completed else 0.0

    # Ensure last 7 days exist
    daily_records: List[DailyUserRecord] = []
    for d in range(now_day - 6, now_day + 1):
        info = day_map.get(d, {"assigned": 1, "completed": 1, "skipped": 0, "est": 30.0, "act": 30.0, "xp": 50.0})
        dow = int(d % 7)
        daily_records.append(
            DailyUserRecord(
                user_id=user_hash,
                day=d,
                day_of_week=dow,
                quests_assigned=max(1, info["assigned"]),
                quests_completed=info["completed"],
                quests_skipped=info["skipped"],
                est_minutes=info["est"],
                actual_minutes=info["act"],
                xp_earned=info["xp"],
                tsb=0.0,
            )
        )

    # Real-time feature extraction
    feat_vec = build_realtime_feature_vector(
        daily_records,
        tomorrow_dow=tomorrow_dow,
        tomorrow_planned_load=tomorrow_planned_load,
    )

    # Calibrated risk estimation heuristic / logistic baseline
    # Features:
    # 0: lag_1, 7: r3_comp, 8: r7_comp, 10: r3_skip, 13: streak, 14: days_since_comp, 18: overrun, 22: tsb
    lag_1 = feat_vec[0]
    r3_comp = feat_vec[7]
    r7_comp = feat_vec[8]
    r3_skip = feat_vec[10]
    days_since_comp = feat_vec[14]
    overrun = feat_vec[18]
    tsb = feat_vec[22]

    # Logistic risk formulation calibrated on simulation data
    z = (
        0.5
        - 1.8 * lag_1
        - 1.2 * r3_comp
        - 0.8 * r7_comp
        + 1.5 * r3_skip
        + 0.15 * days_since_comp
        + 0.4 * max(0.0, overrun - 1.2)
        - 0.02 * tsb
    )
    risk_score = float(1.0 / (1.0 + np.exp(-np.clip(z, -10.0, 10.0))))

    # Identify contributing factors
    top_factors = []
    if lag_1 < 0.5:
        top_factors.append("Incomplete quests in the preceding day")
    if r3_comp < 0.6:
        top_factors.append("Declining 3-day completion rate (< 60%)")
    if r3_skip > 0.3:
        top_factors.append("Elevated skip rate over past 3 days")
    if days_since_comp > 1:
        top_factors.append(f"{int(days_since_comp)} days elapsed since last completed quest")
    if overrun > 1.3:
        top_factors.append("Recent quests taking significantly longer than estimated")
    if tsb < -20.0:
        top_factors.append("Accumulated physical/cognitive fatigue (TSB < -20)")
    if cur_streak > 3 and risk_score > 0.4:
        top_factors.append(f"Valuable {cur_streak}-day streak under acute relapse threat")

    if not top_factors:
        top_factors.append("Consistent habit cadence and strong completion history")

    # Evaluate JITAI intervention
    decision: JITAIDecision = global_jitai_engine.evaluate_intervention(
        user_id=user_hash,
        current_day=now_day,
        predicted_miss_risk=risk_score,
        current_streak=cur_streak,
        readiness_tsb=tsb,
    )

    return RiskResponse(
        user_id_hash=user_hash,
        risk_score=round(decision.risk_score, 4),
        risk_level=decision.risk_level,
        top_factors=top_factors,
        suggested_intervention=decision.suggested_intervention.value,
        rationale=decision.rationale,
        nudge_suppressed_by_budget=decision.nudge_suppressed_by_budget,
        research_metadata={
            "model_version": "v1.0.0-adherence-jitai",
            "feature_dim": len(FEATURE_COLUMNS),
            "research_enabled": rconfig.RESEARCH_ENABLED,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )
