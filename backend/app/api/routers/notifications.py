from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Notification, DeviceToken
from app.schemas.schemas import NotificationResponse, DeviceTokenRequest

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationResponse])
async def get_notifications(
    limit: int = Query(30, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Notification).where(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc()).offset(offset).limit(limit)
    )
    return [NotificationResponse.model_validate(n) for n in res.scalars().all()]


@router.post("/device-token")
async def register_device_token(
    req: DeviceTokenRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Store or update an FCM/APNs push notification token for the current device."""
    res = await db.execute(select(DeviceToken).where(DeviceToken.token == req.token))
    existing = res.scalars().first()
    if existing:
        existing.user_id = current_user.id
        existing.platform = req.platform
    else:
        db.add(DeviceToken(user_id=current_user.id, token=req.token, platform=req.platform))
    await db.commit()
    return {"message": "Device push token registered.", "platform": req.platform}


@router.put("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == current_user.id
        )
    )
    notif = res.scalars().first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")

    notif.is_read = True
    await db.commit()
    await db.refresh(notif)
    return NotificationResponse.model_validate(notif)


@router.put("/read-all")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Notification).where(
            Notification.user_id == current_user.id, Notification.is_read == False
        )
    )
    for notif in res.scalars().all():
        notif.is_read = True
    await db.commit()
    return {"message": "All notifications marked as read"}
