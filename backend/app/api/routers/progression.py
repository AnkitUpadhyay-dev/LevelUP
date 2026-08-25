from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Profile, Streak, XPTransaction
from app.schemas.schemas import (
    ProgressionOverviewResponse, ProfileResponse, AttributeRadarItem, RankInfo
)
from app.services.progression_engine import calculate_and_update_rank

router = APIRouter(prefix="/progression", tags=["Progression"])


@router.get("/overview", response_model=ProgressionOverviewResponse)
async def get_progression_overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_res = await db.execute(select(Profile).where(Profile.user_id == current_user.id))
    profile = prof_res.scalars().first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)

    # 8-Attribute radar items
    radar_data = [
        AttributeRadarItem(attribute="STR (Strength)", value=profile.str_points, fullMark=100),
        AttributeRadarItem(attribute="END (Endurance)", value=profile.end_points, fullMark=100),
        AttributeRadarItem(attribute="INT (Knowledge)", value=profile.int_points, fullMark=100),
        AttributeRadarItem(attribute="FOC (Focus)", value=profile.foc_points, fullMark=100),
        AttributeRadarItem(attribute="DEX (Skill)", value=profile.dex_points, fullMark=100),
        AttributeRadarItem(attribute="DISC (Discipline)", value=profile.disc_points, fullMark=100),
        AttributeRadarItem(attribute="SOC (Social)", value=profile.soc_points, fullMark=100),
        AttributeRadarItem(attribute="CRE (Creativity)", value=profile.cre_points, fullMark=100),
    ]

    # Rank ladder info
    rank_ladder = ["E", "D", "C", "B", "A", "S", "SS", "SSS"]
    curr_idx = rank_ladder.index(profile.rank) if profile.rank in rank_ladder else 0
    next_rank = rank_ladder[curr_idx + 1] if curr_idx + 1 < len(rank_ladder) else None

    # Fetch recent XP transactions
    tx_res = await db.execute(
        select(XPTransaction).where(XPTransaction.user_id == current_user.id)
        .order_by(XPTransaction.created_at.desc()).limit(10)
    )
    recent_txs = [
        {"id": tx.id, "amount": tx.amount, "source": tx.source, "created_at": tx.created_at.isoformat()}
        for tx in tx_res.scalars().all()
    ]

    # Fetch active streaks
    streaks_res = await db.execute(
        select(Streak).where(Streak.user_id == current_user.id)
    )
    active_streaks = [
        {
            "id": s.id,
            "activity_type": s.activity_type,
            "current_length": s.current_length,
            "longest_length": s.longest_length,
            "last_activity_date": s.last_activity_date.isoformat() if s.last_activity_date else None
        }
        for s in streaks_res.scalars().all()
    ]

    rank_info = RankInfo(
        current_rank=profile.rank,
        next_rank=next_rank,
        score=float(profile.level * 3.5),
        xp_component=float(profile.total_xp),
        completion_rate_component=85.0,
        streak_component=float(sum(s["current_length"] for s in active_streaks)),
        attribute_component=float(sum(r.value for r in radar_data)),
        rank_ladder=rank_ladder
    )

    return ProgressionOverviewResponse(
        profile=ProfileResponse.model_validate(profile),
        attributes_radar=radar_data,
        rank_info=rank_info,
        recent_xp_transactions=recent_txs,
        active_streaks=active_streaks
    )
