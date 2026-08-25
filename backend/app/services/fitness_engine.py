from typing import List, Dict, Any, Tuple
from app.services.progression_engine import calculate_quest_xp

GYM_KEYWORDS = [
    "gym", "weightlifting", "powerlifting", "bodybuilding",
    "weight training", "strength training", "crossfit",
    "lifting", "dumbbell", "barbell", "iron gym", "workout gym"
]


def is_gym_goer(hobbies: List[Any], goals: List[Any] = None) -> bool:
    """
    Checks if the user has gym / weight training as an established hobby or goal.
    If true, the system skips auto-generating generic calisthenics/run quests
    and lets the user handle their own gym workouts, focusing daily quests
    on non-physical goals & hobbies (GATE, coding, music, reading, etc.).
    """
    for hobby in (hobbies or []):
        name = (getattr(hobby, "name", "") or "").lower()
        notes = (getattr(hobby, "notes", "") or "").lower()
        if any(kw in name or kw in notes for kw in GYM_KEYWORDS):
            return True

    for goal in (goals or []):
        title = (getattr(goal, "title", "") or "").lower()
        category = (getattr(goal, "category", "") or "").lower()
        if any(kw in title for kw in GYM_KEYWORDS):
            return True

    return False


def generate_realistic_fitness_quest(
    fitness_level: str = "beginner",
    available_duration: int = 30,
    streak_len: int = 0
) -> Dict[str, Any]:
    """
    Generates a healthy, well-organized, realistic conditioning quest
    custom-tailored to the user's fitness calibration.
    No impossible/punishing quotas (like 100 pushups or 10km runs).
    """
    level_norm = (fitness_level or "beginner").lower()

    if level_norm in ["sedentary", "low"]:
        duration = min(available_duration, 20)
        difficulty = 1
        base_xp = 35
        title = "⚡ Mobility & Foundation Activation"
        attr_rewards = [("STR", 8), ("END", 6), ("DISC", 6)]
        notes = (
            "🎯 Objective: Build daily joint resilience and healthy movement habits.\n\n"
            "📋 Tactical Routine:\n"
            "• 3 min: Dynamic warm-up (Gentle arm circles, neck & shoulder rolls, hip rotations)\n"
            "• 3 sets × 8-10 reps: Wall pushups or Incline pushups (slow 2-sec eccentric)\n"
            "• 3 sets × 10 reps: Chair-assisted bodyweight squats (keep chest proud)\n"
            "• 2 sets × 20 seconds: Dead bug or tabletop core hold (protect lower back)\n"
            "• 3 min: Lower back decompression & hamstring stretch with deep nasal breathing"
        )

    elif level_norm in ["beginner"]:
        duration = min(available_duration, 25)
        difficulty = 2
        base_xp = 45
        title = "⚡ Baseline Conditioning & Posture Circuit"
        attr_rewards = [("STR", 12), ("END", 10), ("DISC", 8)]
        notes = (
            "🎯 Objective: Progressive bodyweight strength and core stabilization.\n\n"
            "📋 Tactical Routine:\n"
            "• 4 min: Dynamic joint prep (wrist circles, shoulder openers, high-knee marches)\n"
            "• 3 sets × 10 reps: Knee pushups or Standard pushups with strict chest-to-floor form\n"
            "• 3 sets × 12 reps: Bodyweight air squats (rest 45s between sets)\n"
            "• 3 sets × 8 reps/side: Bodyweight reverse lunges\n"
            "• 3 sets × 25 seconds: Forearm plank hold (tuck tailbone, squeeze glutes)\n"
            "• 2 min: Cool-down stretch (cobra stretch + child's pose)"
        )

    elif level_norm in ["intermediate"]:
        duration = min(available_duration, 35)
        difficulty = 3
        base_xp = 70
        title = "⚔️ Calisthenics Strength & Kinetic Endurance"
        attr_rewards = [("STR", 18), ("END", 14), ("DISC", 10)]
        notes = (
            "🎯 Objective: Kinetic strength density and tempo control.\n\n"
            "📋 Tactical Routine:\n"
            "• 5 min: Full mobility warm-up & active joint lubrication\n"
            "• 3 sets × 12-15 reps: Standard pushups (3-second negative descent)\n"
            "• 3 sets × 15 reps: Bodyweight squats + 10 jump squats\n"
            "• 3 sets × 10 reps: Pike pushups (deltoid & overhead pressing strength)\n"
            "• 3 sets × 10 reps/leg: Walking lunges\n"
            "• 3 sets × 40 seconds: Hollow body or elbow plank hold\n"
            "• 3 min: Post-circuit cooldown & thoracic spine decompression"
        )

    else:  # advanced
        duration = min(available_duration, 45)
        difficulty = 4
        base_xp = 95
        title = "🔥 High-Threshold Bodyweight Mastery & Core"
        attr_rewards = [("STR", 25), ("END", 20), ("DISC", 12)]
        notes = (
            "🎯 Objective: High-threshold relative strength, explosive power, and core endurance.\n\n"
            "📋 Tactical Routine:\n"
            "• 5 min: Comprehensive joint prep, scapular pull/push activation\n"
            "• 4 sets × 15 reps: Diamond pushups or Decline pushups\n"
            "• 4 sets × 12 reps/leg: Bulgarian split squats (elevated rear foot)\n"
            "• 4 sets × 8-10 reps: Pike to Handstand negative presses\n"
            "• 4 sets × 45 seconds: Hollow body rock holds\n"
            "• 3 sets × 30 seconds: Paced burpee-to-plank intervals\n"
            "• 4 min: Full body active mobility & myofascial stretch"
        )

    xp_reward = calculate_quest_xp(base_xp, difficulty, streak_len)

    return {
        "title": title,
        "category": "Fitness",
        "duration": duration,
        "difficulty": difficulty,
        "xp_reward": xp_reward,
        "attr_rewards": attr_rewards,
        "preferred_slot": "evening",
        "priority": 3,
        "type": "daily",
        "notes": notes,
    }
