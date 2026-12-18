from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Goal, Hobby
from app.schemas.schemas import (
    GoalCreate, GoalUpdate, GoalResponse,
    HobbyCreate, HobbyUpdate, HobbyResponse
)

router = APIRouter(prefix="/goals", tags=["Goals"])


@router.get("", response_model=List[GoalResponse])
async def get_goals(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Goal).where(Goal.user_id == current_user.id).order_by(Goal.priority.desc()).offset(offset).limit(limit)
    )
    return [GoalResponse.model_validate(g) for g in res.scalars().all()]


@router.post("", response_model=GoalResponse)
async def create_goal(
    req: GoalCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    goal = Goal(
        user_id=current_user.id,
        title=req.title,
        category=req.category,
        priority=req.priority,
        deadline=req.deadline,
        status="active"
    )
    db.add(goal)
    await db.commit()
    await db.refresh(goal)
    return GoalResponse.model_validate(goal)


@router.put("/{goal_id}", response_model=GoalResponse)
async def update_goal(
    goal_id: int,
    req: GoalUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Goal).where(Goal.id == goal_id, Goal.user_id == current_user.id)
    )
    goal = res.scalars().first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    for k, v in req.model_dump(exclude_unset=True).items():
        setattr(goal, k, v)

    await db.commit()
    await db.refresh(goal)
    return GoalResponse.model_validate(goal)


@router.delete("/{goal_id}")
async def delete_goal(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Goal).where(Goal.id == goal_id, Goal.user_id == current_user.id)
    )
    goal = res.scalars().first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    await db.delete(goal)
    await db.commit()
    return {"message": "Goal removed from system"}


# Hobbies endpoints
@router.get("/hobbies/list", response_model=List[HobbyResponse])
async def get_hobbies(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Hobby).where(Hobby.user_id == current_user.id).order_by(Hobby.is_primary.desc())
    )
    return [HobbyResponse.model_validate(h) for h in res.scalars().all()]


@router.post("/hobbies/add", response_model=HobbyResponse)
async def add_hobby(
    req: HobbyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    hobby = Hobby(
        user_id=current_user.id,
        name=req.name,
        is_primary=req.is_primary,
        icon=req.icon,
        notes=req.notes
    )
    db.add(hobby)
    await db.commit()
    await db.refresh(hobby)
    return HobbyResponse.model_validate(hobby)


@router.put("/hobbies/{hobby_id}", response_model=HobbyResponse)
async def update_hobby(
    hobby_id: int,
    req: HobbyUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Hobby).where(Hobby.id == hobby_id, Hobby.user_id == current_user.id)
    )
    hobby = res.scalars().first()
    if not hobby:
        raise HTTPException(status_code=404, detail="Hobby not found in system")

    for k, v in req.model_dump(exclude_unset=True).items():
        setattr(hobby, k, v)

    await db.commit()
    await db.refresh(hobby)
    return HobbyResponse.model_validate(hobby)


@router.delete("/hobbies/{hobby_id}")
async def delete_hobby(
    hobby_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Hobby).where(Hobby.id == hobby_id, Hobby.user_id == current_user.id)
    )
    hobby = res.scalars().first()
    if not hobby:
        raise HTTPException(status_code=404, detail="Hobby not found in system")

    await db.delete(hobby)
    await db.commit()
    return {"message": "Hobby successfully purged from Hunter profile"}

