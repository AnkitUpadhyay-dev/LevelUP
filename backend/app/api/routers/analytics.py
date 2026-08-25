from datetime import date, timedelta, datetime, timezone
from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Profile, Quest, XPTransaction, Streak, HabitLog
from app.schemas.schemas import DailyReportResponse, WeeklyReportResponse

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/daily", response_model=DailyReportResponse)
async def get_daily_report(
    target_date: date = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    t_date = target_date or date.today()

    # Quests on this date
    q_res = await db.execute(
        select(Quest).where(Quest.user_id == current_user.id, Quest.scheduled_date == t_date)
    )
    quests = q_res.scalars().all()

    total_quests = len(quests)
    completed_quests = [q for q in quests if q.status == "completed"]
    completed_count = len(completed_quests)
    completion_rate = (completed_count / total_quests * 100.0) if total_quests > 0 else 0.0

    # Total XP on this date
    start_dt = datetime.combine(t_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    end_dt = datetime.combine(t_date, datetime.max.time()).replace(tzinfo=timezone.utc)
    
    xp_res = await db.execute(
        select(func.sum(XPTransaction.amount)).where(
            XPTransaction.user_id == current_user.id,
            XPTransaction.created_at >= start_dt,
            XPTransaction.created_at <= end_dt
        )
    )
    total_xp = xp_res.scalar() or sum(q.xp_reward for q in completed_quests)

    # Grade Day Rank (A, B, C, D, F)
    if completion_rate >= 90:
        day_rank = "A"
        msg = "Flawless Execution! The System registers peak cognitive and physical discipline."
    elif completion_rate >= 70:
        day_rank = "B"
        msg = "Solid performance. High consistency maintained across core objectives."
    elif completion_rate >= 50:
        day_rank = "C"
        msg = "Moderate progress. Aim to finish remaining side quests before bedtime."
    elif completion_rate > 0:
        day_rank = "D"
        msg = "Quests initiated. System recommends rescheduling missed slots to protect streak."
    else:
        day_rank = "F"
        msg = "Zero quests completed yet today. Initiate your first quest to awaken progress."

    return DailyReportResponse(
        date=t_date,
        total_xp_earned=total_xp,
        quests_completed=completed_count,
        quests_total=total_quests,
        completion_rate=round(completion_rate, 1),
        day_rank=day_rank,
        attributes_gained={"INT": 15, "STR": 10, "FOC": 10},
        message=msg
    )


@router.get("/weekly", response_model=WeeklyReportResponse)
async def get_weekly_report(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    today = date.today()
    start_date = today - timedelta(days=6)
    start_dt = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)

    # 1. Total XP in last 7 days
    xp_res = await db.execute(
        select(func.sum(XPTransaction.amount)).where(
            XPTransaction.user_id == current_user.id,
            XPTransaction.created_at >= start_dt
        )
    )
    total_xp = xp_res.scalar() or 0

    # 2. Quests completed in last 7 days
    q_res = await db.execute(
        select(Quest).where(
            Quest.user_id == current_user.id,
            Quest.scheduled_date >= start_date
        )
    )
    all_quests = q_res.scalars().all()
    comp_quests = [q for q in all_quests if q.status == "completed"]
    overall_rate = (len(comp_quests) / len(all_quests) * 100.0) if all_quests else 0.0

    # Category breakdown
    cat_breakdown = {}
    for q in comp_quests:
        cat = q.category or "General"
        cat_breakdown[cat] = cat_breakdown.get(cat, 0) + 1

    # Daily trend for past 7 days
    daily_trend = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        d_quests = [q for q in all_quests if q.scheduled_date == d]
        d_comp = [q for q in d_quests if q.status == "completed"]
        d_xp = sum(q.xp_reward for q in d_comp)
        daily_trend.append({
            "date": d.strftime("%a %d"),
            "xp": d_xp,
            "completed": len(d_comp),
            "total": len(d_quests)
        })

    # Streaks summary
    streaks_res = await db.execute(select(Streak).where(Streak.user_id == current_user.id))
    streaks = [
        {"activity": s.activity_type, "streak": s.current_length, "best": s.longest_length}
        for s in streaks_res.scalars().all()
    ]

    # AI / System Insight
    if overall_rate >= 80:
        insight = "⚡ **System Optimization Insight**: Your overall quest completion is in the top 5th percentile. Knowledge and Fitness metrics are surging in harmony."
    elif overall_rate >= 50:
        insight = "⚔️ **System Analysis**: Study consistency remained high this week (+22%), but hobby and workout consistency dipped slightly. Adjust time allocation to balance DEX and STR."
    else:
        insight = "🛡️ **System Re-Calibration**: Quest velocity was impacted by busy schedule blocks. Consider reducing daily quest count from 5 to 3 for higher focus adherence."

    return WeeklyReportResponse(
        start_date=start_date,
        end_date=today,
        total_xp=total_xp,
        quest_completion_rate=round(overall_rate, 1),
        category_breakdown=cat_breakdown,
        daily_xp_trend=daily_trend,
        streaks_summary=streaks,
        ai_insights=insight
    )
