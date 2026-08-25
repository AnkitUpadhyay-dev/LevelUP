from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Achievement, UserAchievement
from app.schemas.schemas import AchievementResponse
from app.services.progression_engine import init_default_achievements

router = APIRouter(prefix="/achievements", tags=["Achievements"])


@router.get("", response_model=List[AchievementResponse])
async def get_achievements(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await init_default_achievements(db)

    # All achievements
    ach_res = await db.execute(select(Achievement))
    achievements = ach_res.scalars().all()

    # User unlocked map
    ua_res = await db.execute(
        select(UserAchievement).where(UserAchievement.user_id == current_user.id)
    )
    user_ach_map = {ua.achievement_id: ua.unlocked_at for ua in ua_res.scalars().all()}

    res = []
    for a in achievements:
        unlocked = a.id in user_ach_map
        res.append(AchievementResponse(
            id=a.id,
            code=a.code,
            name=a.name,
            description=a.description,
            icon_url=a.icon_url,
            xp_reward=a.xp_reward,
            unlocked=unlocked,
            unlocked_at=user_ach_map.get(a.id)
        ))

    return res
