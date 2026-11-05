from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Profile, Goal, Hobby, ScheduleBlock, Streak, Notification
from app.schemas.schemas import (
    UserResponse, ProfileResponse, OnboardingRequest, UserUpdate
)
from app.services.scheduling_engine import generate_daily_quests_for_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Profile).where(Profile.user_id == current_user.id))
    profile = res.scalars().first()
    if not profile:
        raise HTTPException(status_code=404, detail="Hunter profile not found")
    return ProfileResponse.model_validate(profile)


@router.put("/profile", response_model=UserResponse)
async def update_user(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if update_data.age is not None and (update_data.age < 1 or update_data.age > 120):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Age must be strictly between 1 and 120 years."
        )

    for key, value in update_data.model_dump(exclude_unset=True).items():
        setattr(current_user, key, value)
    
    await db.commit()
    
    res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.id == current_user.id)
    )
    return UserResponse.model_validate(res.scalars().first())


@router.post("/onboard", response_model=UserResponse)
async def onboard_user(
    req: OnboardingRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    PRD §6.1 System Awakening Onboarding Flow.
    Stores basic info, fixed schedule blocks, goals with priorities, hobbies,
    and generates the first tentative daily quest plan.
    """
    if req.age is not None and (req.age < 1 or req.age > 120):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Age must be strictly between 1 and 120 years."
        )

    current_user.name = req.name
    current_user.age = req.age
    current_user.height = req.height
    current_user.weight = req.weight
    current_user.gender = req.gender
    current_user.fitness_level = req.fitness_level
    current_user.wake_time = req.wake_time
    current_user.sleep_time = req.sleep_time
    current_user.is_onboarded = True

    # 1. Clear old schedules & insert new
    existing_scheds = await db.execute(select(ScheduleBlock).where(ScheduleBlock.user_id == current_user.id))
    for s in existing_scheds.scalars().all():
        await db.delete(s)
    
    for s_in in req.schedules:
        db.add(ScheduleBlock(
            user_id=current_user.id,
            day_of_week=s_in.day_of_week,
            start_time=s_in.start_time,
            end_time=s_in.end_time,
            label=s_in.label,
            is_fixed=s_in.is_fixed
        ))

    # 2. Clear old goals & insert new
    existing_goals = await db.execute(select(Goal).where(Goal.user_id == current_user.id))
    for g in existing_goals.scalars().all():
        await db.delete(g)

    for g_in in req.goals:
        db.add(Goal(
            user_id=current_user.id,
            title=g_in.title,
            category=g_in.category,
            priority=g_in.priority,
            deadline=g_in.deadline,
            status="active"
        ))

    # 3. Clear old hobbies & insert new
    existing_hobbies = await db.execute(select(Hobby).where(Hobby.user_id == current_user.id))
    for h in existing_hobbies.scalars().all():
        await db.delete(h)

    for h_in in req.hobbies:
        db.add(Hobby(
            user_id=current_user.id,
            name=h_in.name,
            is_primary=h_in.is_primary,
            icon=h_in.icon
        ))

    # Create awakening notification
    db.add(Notification(
        user_id=current_user.id,
        type="system",
        title="SYSTEM AWAKENING COMPLETE",
        message=f"Welcome, Hunter {req.name}. Your progression protocol is initialized. Daily quests generated."
    ))

    await db.commit()

    # 4. Generate first day quests immediately
    await generate_daily_quests_for_user(current_user.id, date.today(), db)

    # Return refreshed user
    res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.id == current_user.id)
    )
    return UserResponse.model_validate(res.scalars().first())


@router.post("/recovery-tokens/use")
async def use_recovery_token(
    activity_type: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_res = await db.execute(select(Profile).where(Profile.user_id == current_user.id))
    profile = prof_res.scalars().first()
    if not profile or profile.recovery_tokens <= 0:
        raise HTTPException(status_code=400, detail="No recovery tokens available.")

    profile.recovery_tokens -= 1

    # Preserve or restore streak
    streak_res = await db.execute(
        select(Streak).where(Streak.user_id == current_user.id, Streak.activity_type == activity_type)
    )
    streak = streak_res.scalars().first()
    if streak:
        streak.last_activity_date = date.today()

    await db.commit()
    return {"message": "Recovery token consumed. Streak shielded!", "remaining_tokens": profile.recovery_tokens}
