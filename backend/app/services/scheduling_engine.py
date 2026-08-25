from datetime import date, datetime, time, timedelta
from typing import List, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.models import (
    User, Goal, ScheduleBlock, Hobby, Quest, QuestAttributeReward, Streak
)
from app.services.progression_engine import calculate_quest_xp
from app.services.fitness_engine import is_gym_goer, generate_realistic_fitness_quest


def parse_time_to_minutes(time_str: str) -> int:
    try:
        parts = time_str.strip().split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except Exception:
        return 0


def minutes_to_time_str(minutes: int) -> str:
    h = (minutes // 60) % 24
    m = minutes % 60
    return f"{h:02d}:{m:02d}"


def calculate_free_slots(
    wake_time_str: str,
    sleep_time_str: str,
    fixed_blocks: List[ScheduleBlock]
) -> List[Tuple[int, int]]:
    """
    Computes free time intervals [start_min, end_min] between wake and sleep times
    after subtracting all fixed blocks.
    """
    wake_min = parse_time_to_minutes(wake_time_str)
    sleep_min = parse_time_to_minutes(sleep_time_str)

    if sleep_min <= wake_min:
        sleep_min += 24 * 60  # spans past midnight

    # Collect and sort occupied intervals
    occupied = []
    for block in fixed_blocks:
        b_start = parse_time_to_minutes(block.start_time)
        b_end = parse_time_to_minutes(block.end_time)
        if b_end < b_start:
            b_end += 24 * 60
        # Clip to [wake_min, sleep_min]
        clipped_start = max(wake_min, b_start)
        clipped_end = min(sleep_min, b_end)
        if clipped_end > clipped_start:
            occupied.append((clipped_start, clipped_end))

    # Merge overlapping occupied intervals
    occupied.sort(key=lambda x: x[0])
    merged_occupied = []
    for start, end in occupied:
        if not merged_occupied or start > merged_occupied[-1][1]:
            merged_occupied.append([start, end])
        else:
            merged_occupied[-1][1] = max(merged_occupied[-1][1], end)

    # Compute free slots
    free_slots = []
    current_time = wake_min

    for occ_start, occ_end in merged_occupied:
        if occ_start > current_time:
            # Found a free window
            if (occ_start - current_time) >= 15:  # at least 15 min
                free_slots.append((current_time, occ_start))
        current_time = max(current_time, occ_end)

    if sleep_min > current_time and (sleep_min - current_time) >= 15:
        free_slots.append((current_time, sleep_min))

    return free_slots


async def generate_daily_quests_for_user(
    user_id: int,
    target_date: date,
    db: AsyncSession
) -> List[Quest]:
    """
    Constraint-Based Quest Generation Engine implementing PRD §6.3.
    Intelligently respects gym goers by omitting generic fitness quests
    and focusing on non-physical goals & hobbies (GATE, coding, music, reading).
    For non-gym users, provides well-organized realistic workouts matching their fitness calibration.
    """
    # 1. Fetch User
    user_res = await db.execute(select(User).where(User.id == user_id))
    user = user_res.scalars().first()
    if not user:
        return []

    # 2. Fetch User's active Goals
    goals_res = await db.execute(
        select(Goal).where(Goal.user_id == user_id, Goal.status == "active").order_by(Goal.priority.desc())
    )
    goals = goals_res.scalars().all()

    # 3. Fetch Hobbies
    hobbies_res = await db.execute(
        select(Hobby).where(Hobby.user_id == user_id).order_by(Hobby.is_primary.desc())
    )
    hobbies = hobbies_res.scalars().all()

    # 4. Fetch Fixed Schedule Blocks for current day of week
    target_dow = target_date.weekday()  # 0 = Monday, 6 = Sunday
    schedules_res = await db.execute(
        select(ScheduleBlock).where(
            ScheduleBlock.user_id == user_id,
            (ScheduleBlock.day_of_week == target_dow) | (ScheduleBlock.day_of_week == -1)
        )
    )
    fixed_blocks = schedules_res.scalars().all()

    # 5. Fetch Active Streaks
    streaks_res = await db.execute(select(Streak).where(Streak.user_id == user_id))
    streaks = {s.activity_type.lower(): s.current_length for s in streaks_res.scalars().all()}

    # 6. Check if quests already exist for this date
    existing_quests_res = await db.execute(
        select(Quest).where(Quest.user_id == user_id, Quest.scheduled_date == target_date)
    )
    existing_quests = existing_quests_res.scalars().all()
    if existing_quests:
        return existing_quests

    # 7. Compute free time windows
    wake_time = user.wake_time or "07:00"
    sleep_time = user.sleep_time or "23:00"
    free_slots = calculate_free_slots(wake_time, sleep_time, fixed_blocks)

    # 8. Check if user is a Gym Goer
    user_has_gym = is_gym_goer(hobbies, goals)

    # 9. Prepare candidate quest blueprints based on Goals & Hobbies
    candidates = []

    # Process goals
    for goal in goals:
        cat = goal.category.lower()
        title_lower = goal.title.lower()
        streak_len = streaks.get(cat, 0)
        
        # If user has gym as a hobby, do NOT bother them with auto fitness quests
        if "fitness" in cat or "workout" in title_lower or "gym" in title_lower:
            if user_has_gym:
                continue  # User manages their own gym schedule; do not auto-generate fitness quest
            else:
                # Non-gym user with fitness goal: generate realistic, structured routine
                fit_quest = generate_realistic_fitness_quest(
                    fitness_level=user.fitness_level,
                    available_duration=30,
                    streak_len=streak_len
                )
                candidates.append(fit_quest)
                continue

        # Determine duration & difficulty based on priority
        if goal.priority >= 4:
            duration = 45
            difficulty = 3
            base_xp = 80
        elif goal.priority >= 2:
            duration = 30
            difficulty = 2
            base_xp = 50
        else:
            duration = 20
            difficulty = 1
            base_xp = 30

        # Attribute rewards matching non-physical categories
        if "knowledge" in cat or "study" in cat or "learn" in cat or "gate" in title_lower:
            title = f"⚔️ {goal.title} Deep Session"
            attr_rewards = [("INT", 20), ("FOC", 15)]
            preferred_slot = "morning"  # 08:00 - 14:00
            notes = "🎯 Focus on high-retention active recall, problem sets, or core chapter mastery without distraction."
        elif "hobby" in cat or "music" in cat or "guitar" in title_lower or "art" in cat:
            title = f"🎨 {goal.title} Practice"
            attr_rewards = [("DEX", 14), ("CRE", 12)]
            preferred_slot = "night"    # 20:00 - 23:00
            notes = "🎯 Deliberate practice on technique, finger dexterity, or creative repertoire."
        else:
            title = f"⚡ {goal.title} Focus"
            attr_rewards = [("DISC", 15), ("FOC", 10)]
            preferred_slot = "afternoon"
            notes = "🎯 Targeted discipline block to advance your primary objective."

        xp_calc = calculate_quest_xp(base_xp, difficulty, streak_len)

        candidates.append({
            "title": title,
            "category": goal.category,
            "duration": duration,
            "difficulty": difficulty,
            "xp_reward": xp_calc,
            "attr_rewards": attr_rewards,
            "preferred_slot": preferred_slot,
            "priority": goal.priority,
            "type": "daily",
            "notes": notes,
        })

    # Add primary non-physical hobby if not covered
    for hobby in hobbies:
        h_name_lower = hobby.name.lower()
        if not any(h_name_lower in c["title"].lower() for c in candidates):
            # If hobby is gym, do NOT generate quest; user handles it independently
            if any(kw in h_name_lower for kw in ["gym", "weightlifting", "powerlifting", "bodybuilding"]):
                continue

            candidates.append({
                "title": f"{hobby.icon} {hobby.name} Mastery Session",
                "category": "Hobbies",
                "duration": 25,
                "difficulty": 2,
                "xp_reward": calculate_quest_xp(45, 2, streaks.get("hobby", 0)),
                "attr_rewards": [("DEX", 12), ("CRE", 10)],
                "preferred_slot": "night",
                "priority": 3,
                "type": "daily",
                "notes": f"🎯 Dedicated {hobby.name} session for creative decompression and dexterity development."
            })
            break

    # 10. Fit candidate quests into free slots with time allocation
    created_quests = []
    current_slot_idx = 0
    slot_cursor_min = 0

    if free_slots:
        slot_cursor_min = free_slots[0][0]

    for cand in candidates:
        duration = cand["duration"]
        assigned_start = None
        assigned_end = None

        # Find a free slot that can accommodate this duration
        while current_slot_idx < len(free_slots):
            slot_start, slot_end = free_slots[current_slot_idx]
            if slot_cursor_min < slot_start:
                slot_cursor_min = slot_start

            if (slot_end - slot_cursor_min) >= duration:
                # Fits!
                assigned_start = slot_cursor_min
                assigned_end = slot_cursor_min + duration
                slot_cursor_min += duration + 10  # 10 min breather buffer
                break
            else:
                # Advance to next free slot
                current_slot_idx += 1
                if current_slot_idx < len(free_slots):
                    slot_cursor_min = free_slots[current_slot_idx][0]

        # If no strict free slot left, place at default evening time
        if assigned_start is None:
            assigned_start = parse_time_to_minutes("20:00")
            assigned_end = assigned_start + duration

        # Create Quest instance
        quest = Quest(
            user_id=user_id,
            title=cand["title"],
            type=cand["type"],
            duration_minutes=cand["duration"],
            difficulty=cand["difficulty"],
            xp_reward=cand["xp_reward"],
            category=cand["category"],
            scheduled_date=target_date,
            scheduled_start=minutes_to_time_str(assigned_start),
            scheduled_end=minutes_to_time_str(assigned_end),
            notes=cand.get("notes"),
            status="pending"
        )
        db.add(quest)
        await db.flush()

        # Add Attribute Rewards
        for attr, pts in cand["attr_rewards"]:
            rew = QuestAttributeReward(
                quest_id=quest.id,
                attribute=attr,
                points=pts
            )
            db.add(rew)

        created_quests.append(quest)

    await db.commit()

    # Re-query with eager relationships
    refetched_res = await db.execute(
        select(Quest).where(Quest.user_id == user_id, Quest.scheduled_date == target_date)
    )
    return refetched_res.scalars().all()
