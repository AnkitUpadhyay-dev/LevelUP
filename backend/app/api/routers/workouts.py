from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Workout, WorkoutLog
from app.schemas.schemas import (
    WorkoutCreate, WorkoutResponse, WorkoutLogCreate, WorkoutLogResponse
)
from app.services.progression_engine import add_xp_and_attributes, update_activity_streak

router = APIRouter(prefix="/workouts", tags=["Workouts"])


@router.get("", response_model=List[WorkoutResponse])
async def get_workouts(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Workout).where(Workout.user_id == current_user.id)
        .order_by(Workout.id.asc()).offset(offset).limit(limit)
    )
    workouts = res.scalars().all()

    # Prepopulate default workouts if none on first page
    if not workouts and offset == 0:
        defaults = [
            {
                "title": "⚔️ Upper Body Calisthenics Routine",
                "duration_minutes": 35,
                "difficulty": 2,
                "exercises_json": [
                    {"name": "Standard Push-Ups", "target_sets": 3, "target_reps": 15},
                    {"name": "Diamond Push-Ups", "target_sets": 3, "target_reps": 10},
                    {"name": "Pike Push-Ups (Shoulders)", "target_sets": 3, "target_reps": 8},
                    {"name": "Plank Hold", "target_sets": 3, "target_reps": "45 sec"},
                ]
            },
            {
                "title": "⚡ Lower Body & Core Blitz",
                "duration_minutes": 30,
                "difficulty": 2,
                "exercises_json": [
                    {"name": "Bodyweight Squats", "target_sets": 4, "target_reps": 20},
                    {"name": "Walking Lunges", "target_sets": 3, "target_reps": 12},
                    {"name": "Hanging Leg Raises / Leg Tucks", "target_sets": 3, "target_reps": 12},
                    {"name": "Wall Sit", "target_sets": 3, "target_reps": "40 sec"},
                ]
            },
            {
                "title": "🔥 Cardio Endurance & Agility",
                "duration_minutes": 25,
                "difficulty": 3,
                "exercises_json": [
                    {"name": "Jump Rope / High Knees", "target_sets": 4, "target_reps": "60 sec"},
                    {"name": "Burpees", "target_sets": 3, "target_reps": 10},
                    {"name": "Mountain Climbers", "target_sets": 3, "target_reps": 20},
                ]
            }
        ]
        for d in defaults:
            db.add(Workout(user_id=current_user.id, **d))
        await db.commit()

        res2 = await db.execute(select(Workout).where(Workout.user_id == current_user.id))
        workouts = res2.scalars().all()

    return [WorkoutResponse.model_validate(w) for w in workouts]


@router.post("", response_model=WorkoutResponse)
async def create_workout(
    req: WorkoutCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    workout = Workout(
        user_id=current_user.id,
        title=req.title,
        exercises_json=req.exercises_json,
        duration_minutes=req.duration_minutes,
        difficulty=req.difficulty
    )
    db.add(workout)
    await db.commit()
    await db.refresh(workout)
    return WorkoutResponse.model_validate(workout)


@router.post("/log", response_model=WorkoutLogResponse)
async def log_workout(
    req: WorkoutLogCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Workout).where(Workout.id == req.workout_id, Workout.user_id == current_user.id)
    )
    workout = res.scalars().first()
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")

    log = WorkoutLog(
        workout_id=req.workout_id,
        user_id=current_user.id,
        sets_reps_json=req.sets_reps_json,
        notes=req.notes
    )
    db.add(log)

    # Award STR + END attributes and XP
    await add_xp_and_attributes(
        user_id=current_user.id,
        base_xp=workout.duration_minutes * 2 + workout.difficulty * 15,
        attributes_delta={"STR": 15, "END": 10},
        source=f"workout_{workout.id}",
        db=db
    )

    # Update workout streak
    await update_activity_streak(current_user.id, "workout", db)

    await db.commit()
    await db.refresh(log)
    return WorkoutLogResponse.model_validate(log)


@router.get("/logs", response_model=List[WorkoutLogResponse])
async def get_workout_logs(
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(WorkoutLog).where(WorkoutLog.user_id == current_user.id)
        .order_by(WorkoutLog.completed_at.desc()).offset(offset).limit(limit)
    )
    return [WorkoutLogResponse.model_validate(log) for log in res.scalars().all()]
