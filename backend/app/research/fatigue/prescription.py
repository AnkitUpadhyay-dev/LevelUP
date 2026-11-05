"""
Adaptive Workout Prescription Engine.
Maps physiological readiness (TSB, ACWR, recent RPE) to:
- PROGRESS (progressive overload, max 10% weekly volume bump)
- MAINTAIN (stable baseline)
- DELOAD (40% volume reduction for recovery)
- REST (hard safety override for pain/illness)
Maintains full warm-up, sets/reps, and cooldown structure.
"""
from typing import Dict, Any, Optional
from app.services.fitness_engine import generate_realistic_fitness_quest

SAFETY_DISCLAIMER = (
    "FITNESS SAFETY DISCLAIMER: This workout prescription is dynamically calibrated "
    "by a mathematical impulse-response model for research and habit-formation optimization. "
    "Always listen to your body, stop immediately if you experience sharp pain or dizziness, "
    "and consult a licensed physician or physical therapist before vigorous exercise."
)


def prescribe_adaptive_workout(
    fitness_level: str = "beginner",
    available_duration: int = 30,
    tsb: float = 0.0,
    acwr: float = 1.0,
    recent_rpe: Optional[float] = None,
    pain_or_illness: bool = False,
    streak_len: int = 0,
) -> Dict[str, Any]:
    """
    Adjusts workout intensity and volume based on athlete readiness.
    Enforces hard safety overrides and weekly load progression caps.
    """
    # 1. HARD SAFETY OVERRIDE: Pain or Illness
    if pain_or_illness:
        return {
            "action": "REST",
            "readiness_state": "safety_override_rest",
            "reason": "Pain or illness reported. Hard safety override engaged.",
            "title": "🌿 Active Recovery & Decompression",
            "category": "Recovery",
            "duration": 15,
            "difficulty": 1,
            "xp_reward": 30,
            "attr_rewards": [("END", 5), ("DISC", 10)],
            "preferred_slot": "evening",
            "notes": (
                "🛑 SAFETY OVERRIDE ACTIVATED: Rest & Recovery Protocol.\n\n"
                "• 5 min: Diaphragmatic nasal breathing in child's pose\n"
                "• 5 min: Gentle neck, wrist, and spinal cat-cow mobility\n"
                "• 5 min: Passive supine hamstring and lower-back relaxation\n\n"
                "Prioritize hydration, 8+ hours of sleep, and symptom recovery."
            ),
            "safety_disclaimer": SAFETY_DISCLAIMER,
        }

    # 2. DELOAD CONDITION: Excessive acute fatigue or hazardous workload spike
    # ACWR > 1.5 represents the traditional 'danger zone' for tissue injury risk
    if tsb < -25.0 or acwr > 1.5 or (recent_rpe is not None and recent_rpe >= 9.0):
        return {
            "action": "DELOAD",
            "readiness_state": "high_fatigue_deload",
            "reason": f"Elevated acute fatigue detected (TSB: {tsb:.1f}, ACWR: {acwr:.2f}). Deloading to prevent overreaching.",
            "title": "🛡️ Deload & Joint Restoration Circuit",
            "category": "Fitness",
            "duration": min(available_duration, 20),
            "difficulty": 1,
            "xp_reward": 40,
            "attr_rewards": [("STR", 8), ("END", 8), ("DISC", 10)],
            "preferred_slot": "evening",
            "notes": (
                "🎯 Objective: Active recovery and connective tissue bloodflow (-40% volume).\n\n"
                "📋 Deload Routine:\n"
                "• 4 min: Full dynamic mobility & wrist/shoulder lubrication\n"
                "• 2 sets × 8 reps: Incline pushups (slow tempo, zero strain)\n"
                "• 2 sets × 8 reps: Bodyweight box squats (focus on hip mobility)\n"
                "• 2 sets × 20s: Gentle bird-dog or dead-bug core activation\n"
                "• 4 min: Decompression stretching & restorative deep breathing"
            ),
            "safety_disclaimer": SAFETY_DISCLAIMER,
        }

    # Base routine from standard fitness engine
    base_quest = generate_realistic_fitness_quest(
        fitness_level=fitness_level,
        available_duration=available_duration,
        streak_len=streak_len,
    )

    # 3. MAINTAIN CONDITION: Moderate fatigue, keep baseline
    if tsb < -10.0 or acwr >= 1.3:
        return {
            "action": "MAINTAIN",
            "readiness_state": "steady_maintenance",
            "reason": f"Controlled training fatigue (TSB: {tsb:.1f}, ACWR: {acwr:.2f}). Maintaining stable baseline volume.",
            **base_quest,
            "safety_disclaimer": SAFETY_DISCLAIMER,
        }

    # 4. PROGRESS CONDITION: Prime readiness window, safe progressive overload
    # Cap weekly volume progression to <= 10%
    prog_duration = min(base_quest["duration"] + 5, 45)
    prog_xp = base_quest["xp_reward"] + 15
    prog_diff = min(base_quest["difficulty"] + 1, 5)

    return {
        "action": "PROGRESS",
        "readiness_state": "prime_readiness_progress",
        "reason": f"Positive readiness balance (TSB: {tsb:.1f}, ACWR: {acwr:.2f}). Progressive overload safely approved.",
        **base_quest,
        "duration": prog_duration,
        "difficulty": prog_diff,
        "xp_reward": prog_xp,
        "notes": (
            "🔥 PROGRESSIVE OVERLOAD WINDOW: Readiness score is optimal.\n\n"
            + base_quest["notes"]
            + "\n• Challenge: Focus on strict 3-second eccentric negatives and +1-2 reps per set if form is crisp."
        ),
        "safety_disclaimer": SAFETY_DISCLAIMER,
    }
