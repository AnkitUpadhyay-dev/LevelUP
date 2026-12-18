from datetime import date, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Habit, HabitLog
from app.schemas.schemas import HabitCreate, HabitResponse, HabitLogEntry
from app.services.progression_engine import add_xp_and_attributes

router = APIRouter(prefix="/habits", tags=["Habits"])


@router.get("", response_model=List[HabitResponse])
async def get_habits(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Habit).options(selectinload(Habit.logs)).where(Habit.user_id == current_user.id)
        .order_by(Habit.id.asc()).offset(offset).limit(limit)
    )
    habits = res.scalars().all()

    # If user has 0 habits on first page, add defaults
    if not habits and offset == 0:
        defaults = [
            {"name": "Morning Hydration & Sunlight", "frequency": "daily", "icon": "☀️", "category": "Health"},
            {"name": "Read 10 Pages", "frequency": "daily", "icon": "📚", "category": "Knowledge"},
            {"name": "10-Min Evening Reflection", "frequency": "daily", "icon": "🌙", "category": "Discipline"},
        ]
        for d in defaults:
            db.add(Habit(user_id=current_user.id, **d))
        await db.commit()

        res2 = await db.execute(
            select(Habit).options(selectinload(Habit.logs)).where(Habit.user_id == current_user.id)
        )
        habits = res2.scalars().all()

    today = date.today()
    response_list = []

    for h in habits:
        # Check today's completion
        today_completed = any(log.logged_date == today and log.completed for log in h.logs)

        # Compute current streak
        streak = 0
        check_date = today
        # If not done today, check starting yesterday
        if not today_completed:
            check_date = today - timedelta(days=1)

        dates_completed = {log.logged_date for log in h.logs if log.completed}
        while check_date in dates_completed:
            streak += 1
            check_date -= timedelta(days=1)

        # Recent 7 days history
        history = []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            history.append(HabitLogEntry(logged_date=d, completed=(d in dates_completed)))

        response_list.append(HabitResponse(
            id=h.id,
            user_id=h.user_id,
            name=h.name,
            frequency=h.frequency,
            icon=h.icon,
            category=h.category,
            created_at=h.created_at,
            today_completed=today_completed,
            streak=streak,
            recent_history=history
        ))

    return response_list


@router.post("", response_model=HabitResponse)
async def create_habit(
    req: HabitCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    habit = Habit(
        user_id=current_user.id,
        name=req.name,
        frequency=req.frequency,
        icon=req.icon,
        category=req.category
    )
    db.add(habit)
    await db.commit()
    await db.refresh(habit)

    return HabitResponse(
        id=habit.id,
        user_id=habit.user_id,
        name=habit.name,
        frequency=habit.frequency,
        icon=habit.icon,
        category=habit.category,
        created_at=habit.created_at,
        today_completed=False,
        streak=0,
        recent_history=[]
    )


@router.post("/{habit_id}/log")
async def toggle_habit_log(
    habit_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Habit).where(Habit.id == habit_id, Habit.user_id == current_user.id)
    )
    habit = res.scalars().first()
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    today = date.today()
    log_res = await db.execute(
        select(HabitLog).where(
            HabitLog.habit_id == habit_id,
            HabitLog.user_id == current_user.id,
            HabitLog.logged_date == today
        )
    )
    log = log_res.scalars().first()

    if log:
        log.completed = not log.completed
        is_done = log.completed
    else:
        log = HabitLog(
            habit_id=habit_id,
            user_id=current_user.id,
            logged_date=today,
            completed=True
        )
        db.add(log)
        is_done = True

    # Award XP if completed
    if is_done:
        await add_xp_and_attributes(
            user_id=current_user.id,
            base_xp=15,
            attributes_delta={"DISC": 5},
            source=f"habit_{habit.id}",
            db=db
        )

    await db.commit()
    return {"message": "Habit updated", "completed": is_done}


@router.delete("/{habit_id}")
async def delete_habit(
    habit_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Habit).where(Habit.id == habit_id, Habit.user_id == current_user.id)
    )
    habit = res.scalars().first()
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    await db.delete(habit)
    await db.commit()
    return {"message": "Habit deleted"}
