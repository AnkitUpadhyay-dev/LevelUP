import math
from datetime import date, timedelta, datetime, timezone
from typing import Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

from app.models.models import (
    Profile, Streak, XPTransaction, Achievement, UserAchievement, 
    Quest, Notification, AttributeSnapshot
)


def calculate_xp_for_level(level: int) -> int:
    """Formula: XP_required(level) = floor(100 * level^1.5)"""
    return math.floor(100 * (level ** 1.5))


def calculate_quest_xp(base_xp: int, difficulty: int, streak_length: int = 0) -> int:
    """
    XP = base_XP * (1 + difficulty * 0.2) * (1 + streak_bonus)
    streak_bonus = min(streak_length * 0.05, 0.50) -> max 50% bonus
    """
    difficulty_multiplier = 1.0 + (difficulty * 0.2)
    streak_bonus = min(streak_length * 0.05, 0.50)
    total_xp = round(base_xp * difficulty_multiplier * (1.0 + streak_bonus))
    return max(total_xp, 10)


async def add_xp_and_attributes(
    user_id: int,
    base_xp: int,
    attributes_delta: Dict[str, int],
    source: str,
    quest_id: int = None,
    db: AsyncSession = None
) -> Dict[str, Any]:
    # Fetch profile
    result = await db.execute(select(Profile).where(Profile.user_id == user_id))
    profile = result.scalars().first()
    if not profile:
        profile = Profile(user_id=user_id)
        db.add(profile)
        await db.flush()

    # Apply attribute increases
    for attr, pts in attributes_delta.items():
        attr_lower = attr.lower()
        field_name = f"{attr_lower}_points"
        if hasattr(profile, field_name):
            current_val = getattr(profile, field_name) or 10
            setattr(profile, field_name, current_val + pts)
            
            # Record snapshot
            snapshot = AttributeSnapshot(
                user_id=user_id,
                attribute=attr.upper(),
                value=current_val + pts
            )
            db.add(snapshot)

    # Award XP
    profile.total_xp += base_xp
    profile.current_xp += base_xp
    
    # Record transaction
    tx = XPTransaction(
        user_id=user_id,
        amount=base_xp,
        source=source,
        quest_id=quest_id
    )
    db.add(tx)

    # Level Up loop
    leveled_up = False
    new_levels_count = 0
    while profile.current_xp >= profile.xp_to_next_level:
        profile.current_xp -= profile.xp_to_next_level
        profile.level += 1
        profile.xp_to_next_level = calculate_xp_for_level(profile.level)
        leveled_up = True
        new_levels_count += 1

    if leveled_up:
        notif = Notification(
            user_id=user_id,
            type="level_up",
            title="SYSTEM AWAKENING: LEVEL UP!",
            message=f"Congratulations! You reached Level {profile.level}. New strength has been unlocked."
        )
        db.add(notif)

    # Recalculate rank
    rank = await calculate_and_update_rank(profile, user_id, db)

    # Check for unlocked achievements
    new_achievements = await check_and_award_achievements(user_id, db)

    await db.flush()

    return {
        "xp_awarded": base_xp,
        "new_level": profile.level,
        "leveled_up": leveled_up,
        "current_xp": profile.current_xp,
        "xp_to_next_level": profile.xp_to_next_level,
        "total_xp": profile.total_xp,
        "rank": rank,
        "attributes_gained": attributes_delta,
        "new_achievements": new_achievements,
    }


async def update_activity_streak(user_id: int, activity_type: str, db: AsyncSession) -> Dict[str, Any]:
    today = date.today()
    result = await db.execute(
        select(Streak).where(Streak.user_id == user_id, Streak.activity_type == activity_type)
    )
    streak = result.scalars().first()

    if not streak:
        streak = Streak(
            user_id=user_id,
            activity_type=activity_type,
            current_length=1,
            longest_length=1,
            last_activity_date=today
        )
        db.add(streak)
        await db.flush()
        return {"current": 1, "longest": 1, "status": "started"}

    if streak.last_activity_date == today:
        # Already logged today
        return {"current": streak.current_length, "longest": streak.longest_length, "status": "already_logged"}

    if streak.last_activity_date == today - timedelta(days=1):
        # Consecutive day!
        streak.current_length += 1
        if streak.current_length > streak.longest_length:
            streak.longest_length = streak.current_length
        streak.last_activity_date = today
        status = "incremented"
    else:
        # Missed day -> reset to 1
        streak.current_length = 1
        streak.last_activity_date = today
        status = "reset"

    await db.flush()
    return {"current": streak.current_length, "longest": streak.longest_length, "status": status}


async def calculate_and_update_rank(profile: Profile, user_id: int, db: AsyncSession) -> str:
    """
    Ranks: E -> D -> C -> B -> A -> S -> SS -> SSS
    Rank score formula (0 - 100+):
    - Level contribution: level * 3 (up to 40 pts)
    - Total attribute points: sum(attr) / 10 (up to 30 pts)
    - Completed quests in last 7 days: count * 2 (up to 20 pts)
    - Active streaks: sum(streaks) * 1.5 (up to 10 pts)
    """
    total_attr = (
        profile.str_points + profile.end_points + profile.int_points +
        profile.foc_points + profile.dex_points + profile.disc_points +
        profile.soc_points + profile.cre_points
    )
    
    # Recent quests
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    q_result = await db.execute(
        select(func.count(Quest.id)).where(
            Quest.user_id == user_id,
            Quest.status == "completed",
            Quest.completed_at >= seven_days_ago
        )
    )
    recent_quests_count = q_result.scalar() or 0

    # Streaks
    s_result = await db.execute(
        select(func.sum(Streak.current_length)).where(Streak.user_id == user_id)
    )
    total_streaks = s_result.scalar() or 0

    score = (
        min(profile.level * 3.0, 40.0) +
        min((total_attr - 80) * 0.25, 30.0) +
        min(recent_quests_count * 2.0, 20.0) +
        min(total_streaks * 1.5, 10.0)
    )

    if score >= 90:
        new_rank = "SSS"
    elif score >= 80:
        new_rank = "SS"
    elif score >= 70:
        new_rank = "S"
    elif score >= 55:
        new_rank = "A"
    elif score >= 40:
        new_rank = "B"
    elif score >= 25:
        new_rank = "C"
    elif score >= 12:
        new_rank = "D"
    else:
        new_rank = "E"

    profile.rank = new_rank
    return new_rank


async def check_and_award_achievements(user_id: int, db: AsyncSession) -> List[Dict[str, Any]]:
    # Get user profile
    result = await db.execute(select(Profile).where(Profile.user_id == user_id))
    profile = result.scalars().first()
    if not profile:
        return []

    # Get unlocked achievement codes
    unlocked_res = await db.execute(
        select(Achievement.code).join(UserAchievement).where(UserAchievement.user_id == user_id)
    )
    unlocked_codes = set(unlocked_res.scalars().all())

    # Check total completed quests
    q_count_res = await db.execute(
        select(func.count(Quest.id)).where(Quest.user_id == user_id, Quest.status == "completed")
    )
    total_completed = q_count_res.scalar() or 0

    # Max streak
    streak_res = await db.execute(
        select(func.max(Streak.longest_length)).where(Streak.user_id == user_id)
    )
    max_streak = streak_res.scalar() or 0

    to_unlock = []

    if "first_step" not in unlocked_codes and total_completed >= 1:
        to_unlock.append("first_step")
    if "scholar" not in unlocked_codes and profile.int_points >= 25:
        to_unlock.append("scholar")
    if "iron_will" not in unlocked_codes and max_streak >= 7:
        to_unlock.append("iron_will")
    if "renaissance" not in unlocked_codes and (
        profile.str_points >= 20 and profile.int_points >= 20 and profile.dex_points >= 20
    ):
        to_unlock.append("renaissance")
    if "boss_slayer" not in unlocked_codes and total_completed >= 25:
        to_unlock.append("boss_slayer")
    if "rank_s" not in unlocked_codes and profile.rank in ["S", "SS", "SSS"]:
        to_unlock.append("rank_s")

    awarded = []
    for code in to_unlock:
        ach_res = await db.execute(select(Achievement).where(Achievement.code == code))
        ach = ach_res.scalars().first()
        if ach:
            ua = UserAchievement(user_id=user_id, achievement_id=ach.id)
            db.add(ua)
            
            # Award achievement XP
            profile.total_xp += ach.xp_reward
            tx = XPTransaction(user_id=user_id, amount=ach.xp_reward, source="achievement")
            db.add(tx)
            
            notif = Notification(
                user_id=user_id,
                type="achievement",
                title=f"ACHIEVEMENT UNLOCKED: {ach.name}",
                message=ach.description
            )
            db.add(notif)
            awarded.append({
                "code": ach.code,
                "name": ach.name,
                "description": ach.description,
                "icon_url": ach.icon_url,
                "xp_reward": ach.xp_reward
            })

    return awarded


async def init_default_achievements(db: AsyncSession):
    defaults = [
        {"code": "first_step", "name": "First Awakening", "description": "Complete your very first quest.", "icon_url": "⚡", "xp_reward": 50},
        {"code": "iron_will", "name": "Iron Will", "description": "Maintain a 7-day streak on any activity.", "icon_url": "🔥", "xp_reward": 150},
        {"code": "scholar", "name": "Grand Scholar", "description": "Reach 25 INT points through study quests.", "icon_url": "📚", "xp_reward": 100},
        {"code": "renaissance", "name": "Renaissance Hunter", "description": "Reach 20 points in STR, INT, and DEX simultaneously.", "icon_url": "👑", "xp_reward": 200},
        {"code": "boss_slayer", "name": "Quest Master", "description": "Complete 25 quests across all categories.", "icon_url": "⚔️", "xp_reward": 250},
        {"code": "rank_s", "name": "S-Rank Hunter", "description": "Attain Rank S or higher through continuous discipline.", "icon_url": "💎", "xp_reward": 500},
    ]

    for item in defaults:
        res = await db.execute(select(Achievement).where(Achievement.code == item["code"]))
        if not res.scalars().first():
            ach = Achievement(**item)
            db.add(ach)
    await db.commit()
