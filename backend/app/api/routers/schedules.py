from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, ScheduleBlock
from app.schemas.schemas import (
    ScheduleBlockCreate, ScheduleBlockUpdate, ScheduleBlockResponse, FreeTimeSlot
)
from app.services.scheduling_engine import calculate_free_slots, minutes_to_time_str

router = APIRouter(prefix="/schedules", tags=["Schedules"])


@router.get("", response_model=List[ScheduleBlockResponse])
async def get_schedules(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(ScheduleBlock).where(ScheduleBlock.user_id == current_user.id).order_by(
            ScheduleBlock.day_of_week.asc(), ScheduleBlock.start_time.asc()
        )
    )
    return [ScheduleBlockResponse.model_validate(s) for s in res.scalars().all()]


@router.post("", response_model=ScheduleBlockResponse)
async def create_schedule(
    req: ScheduleBlockCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    block = ScheduleBlock(
        user_id=current_user.id,
        day_of_week=req.day_of_week,
        start_time=req.start_time,
        end_time=req.end_time,
        label=req.label,
        is_fixed=req.is_fixed
    )
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return ScheduleBlockResponse.model_validate(block)


@router.put("/{block_id}", response_model=ScheduleBlockResponse)
async def update_schedule(
    block_id: int,
    req: ScheduleBlockUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(ScheduleBlock).where(ScheduleBlock.id == block_id, ScheduleBlock.user_id == current_user.id)
    )
    block = res.scalars().first()
    if not block:
        raise HTTPException(status_code=404, detail="Schedule block not found")

    for k, v in req.model_dump(exclude_unset=True).items():
        setattr(block, k, v)

    await db.commit()
    await db.refresh(block)
    return ScheduleBlockResponse.model_validate(block)


@router.delete("/{block_id}")
async def delete_schedule(
    block_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(ScheduleBlock).where(ScheduleBlock.id == block_id, ScheduleBlock.user_id == current_user.id)
    )
    block = res.scalars().first()
    if not block:
        raise HTTPException(status_code=404, detail="Schedule block not found")

    await db.delete(block)
    await db.commit()
    return {"message": "Schedule block removed"}


@router.get("/free-slots", response_model=List[FreeTimeSlot])
async def get_free_slots(
    day_of_week: int = -1,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(ScheduleBlock).where(
        ScheduleBlock.user_id == current_user.id,
        (ScheduleBlock.day_of_week == day_of_week) | (ScheduleBlock.day_of_week == -1)
    )
    res = await db.execute(query)
    blocks = res.scalars().all()

    wake_time = current_user.wake_time or "07:00"
    sleep_time = current_user.sleep_time or "23:00"

    intervals = calculate_free_slots(wake_time, sleep_time, blocks)

    slots = []
    for start_m, end_m in intervals:
        slots.append(FreeTimeSlot(
            start_time=minutes_to_time_str(start_m),
            end_time=minutes_to_time_str(end_m),
            duration_minutes=end_m - start_m
        ))
    return slots
