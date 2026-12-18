from datetime import date, datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Quest, QuestAttributeReward, Profile
from app.schemas.schemas import (
    QuestCreate, QuestUpdate, QuestResponse, QuestCompletionResponse,
    RescheduleRequest
)
from app.services.scheduling_engine import generate_daily_quests_for_user
from app.services.progression_engine import add_xp_and_attributes, update_activity_streak
from app.research.events.service import log_quest_assignment, log_quest_outcome

router = APIRouter(prefix="/quests", tags=["Quests"])


@router.get("", response_model=List[QuestResponse])
async def get_quests(
    target_date: Optional[date] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    t_date = target_date or date.today()
    res = await db.execute(
        select(Quest)
        .options(selectinload(Quest.attribute_rewards))
        .where(Quest.user_id == current_user.id, Quest.scheduled_date == t_date)
        .order_by(Quest.scheduled_start.asc(), Quest.id.asc())
        .offset(offset)
        .limit(limit)
    )
    quests = res.scalars().all()

    # If no quests exist for today (on first page), automatically generate them
    if not quests and offset == 0 and t_date == date.today():
        quests = await generate_daily_quests_for_user(current_user.id, t_date, db)
        # re-query with options
        res2 = await db.execute(
            select(Quest)
            .options(selectinload(Quest.attribute_rewards))
            .where(Quest.user_id == current_user.id, Quest.scheduled_date == t_date)
            .order_by(Quest.scheduled_start.asc())
            .offset(offset)
            .limit(limit)
        )
        quests = res2.scalars().all()

    return [QuestResponse.model_validate(q) for q in quests]


@router.post("/generate", response_model=List[QuestResponse])
async def generate_quests(
    target_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    t_date = target_date or date.today()
    
    # Delete existing pending quests for this day to allow fresh regeneration
    existing = await db.execute(
        select(Quest).where(
            Quest.user_id == current_user.id,
            Quest.scheduled_date == t_date,
            Quest.status == "pending"
        )
    )
    for q in existing.scalars().all():
        await db.delete(q)
    await db.commit()

    quests = await generate_daily_quests_for_user(current_user.id, t_date, db)
    
    res = await db.execute(
        select(Quest)
        .options(selectinload(Quest.attribute_rewards))
        .where(Quest.user_id == current_user.id, Quest.scheduled_date == t_date)
        .order_by(Quest.scheduled_start.asc())
    )
    return [QuestResponse.model_validate(q) for q in res.scalars().all()]


@router.post("", response_model=QuestResponse)
async def create_custom_quest(
    req: QuestCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    t_date = req.scheduled_date or date.today()
    quest = Quest(
        user_id=current_user.id,
        title=req.title,
        type=req.type,
        duration_minutes=req.duration_minutes,
        difficulty=req.difficulty,
        xp_reward=req.duration_minutes * 2 + req.difficulty * 10,
        category=req.category,
        scheduled_date=t_date,
        scheduled_start=req.scheduled_start,
        scheduled_end=req.scheduled_end,
        deadline=req.deadline,
        status="pending"
    )
    db.add(quest)
    await db.flush()

    for r in req.attribute_rewards:
        db.add(QuestAttributeReward(
            quest_id=quest.id,
            attribute=r.attribute.upper(),
            points=r.points
        ))

    await log_quest_assignment(
        user_id=current_user.id,
        quest=quest,
        policy_name="custom_user",
        propensity=1.0,
        db=db
    )

    await db.commit()

    res = await db.execute(
        select(Quest).options(selectinload(Quest.attribute_rewards)).where(Quest.id == quest.id)
    )
    return QuestResponse.model_validate(res.scalars().first())


@router.post("/{quest_id}/start", response_model=QuestResponse)
async def start_quest(
    quest_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Quest).options(selectinload(Quest.attribute_rewards)).where(
            Quest.id == quest_id, Quest.user_id == current_user.id
        )
    )
    quest = res.scalars().first()
    if not quest:
        raise HTTPException(status_code=404, detail="Quest not found")

    quest.status = "active"
    await db.commit()
    await db.refresh(quest)
    return QuestResponse.model_validate(quest)


@router.post("/{quest_id}/complete", response_model=QuestCompletionResponse)
async def complete_quest(
    quest_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Quest).options(selectinload(Quest.attribute_rewards)).where(
            Quest.id == quest_id, Quest.user_id == current_user.id
        )
    )
    quest = res.scalars().first()
    if not quest:
        raise HTTPException(status_code=404, detail="Quest not found")

    if quest.status == "completed":
        raise HTTPException(status_code=400, detail="Quest already completed")

    quest.status = "completed"
    quest.completed_at = datetime.now(timezone.utc)

    # Calculate attribute point map
    attr_delta = {}
    for rew in quest.attribute_rewards:
        attr_delta[rew.attribute] = rew.points

    # If no specific attribute rewards were set, assign defaults based on category
    if not attr_delta:
        cat_lower = quest.category.lower()
        if "fit" in cat_lower or "workout" in cat_lower:
            attr_delta = {"STR": 15, "END": 10}
        elif "study" in cat_lower or "knowledge" in cat_lower:
            attr_delta = {"INT": 20, "FOC": 10}
        elif "hobby" in cat_lower:
            attr_delta = {"DEX": 12, "CRE": 8}
        else:
            attr_delta = {"DISC": 15, "FOC": 5}

    # Award XP & Attributes
    progression_res = await add_xp_and_attributes(
        user_id=current_user.id,
        base_xp=quest.xp_reward,
        attributes_delta=attr_delta,
        source=f"quest_{quest.id}",
        quest_id=quest.id,
        db=db
    )

    # Update activity streak
    streak_act = "study" if "study" in quest.category.lower() or "knowledge" in quest.category.lower() else (
        "workout" if "fit" in quest.category.lower() else "overall"
    )
    streak_info = await update_activity_streak(current_user.id, streak_act, db)

    await log_quest_outcome(
        user_id=current_user.id,
        quest_id=quest.id,
        status="completed",
        actual_minutes=quest.duration_minutes,
        db=db
    )

    await db.commit()

    return QuestCompletionResponse(
        quest=QuestResponse.model_validate(quest),
        xp_awarded=progression_res["xp_awarded"],
        new_level=progression_res["new_level"],
        leveled_up=progression_res["leveled_up"],
        current_xp=progression_res["current_xp"],
        xp_to_next_level=progression_res["xp_to_next_level"],
        total_xp=progression_res["total_xp"],
        rank=progression_res["rank"],
        attributes_gained=progression_res["attributes_gained"],
        streak_update=streak_info,
        new_achievements=progression_res["new_achievements"]
    )


@router.post("/{quest_id}/reschedule", response_model=QuestResponse)
async def reschedule_quest(
    quest_id: int,
    req: RescheduleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    PRD §6.6 Smart Rescheduling:
    - Move to later slot
    - Shorten duration
    - Skip quest
    """
    res = await db.execute(
        select(Quest).options(selectinload(Quest.attribute_rewards)).where(
            Quest.id == quest_id, Quest.user_id == current_user.id
        )
    )
    quest = res.scalars().first()
    if not quest:
        raise HTTPException(status_code=404, detail="Quest not found")

    if req.action == "move":
        if req.new_start_time:
            quest.scheduled_start = req.new_start_time
        if req.new_end_time:
            quest.scheduled_end = req.new_end_time
    elif req.action == "shorten":
        shorter = req.shorter_duration_minutes or max(quest.duration_minutes // 2, 15)
        quest.duration_minutes = shorter
        quest.xp_reward = max(round(quest.xp_reward * (shorter / max(quest.duration_minutes, 1))), 15)
    elif req.action == "skip":
        quest.status = "skipped"

    await db.commit()
    await db.refresh(quest)
    return QuestResponse.model_validate(quest)


@router.delete("/{quest_id}")
async def delete_quest(
    quest_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Quest).where(Quest.id == quest_id, Quest.user_id == current_user.id)
    )
    quest = res.scalars().first()
    if not quest:
        raise HTTPException(status_code=404, detail="Quest not found")

    await db.delete(quest)
    await db.commit()
    return {"message": "Quest deleted"}
