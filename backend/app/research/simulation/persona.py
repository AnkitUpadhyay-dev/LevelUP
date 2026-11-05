"""
Synthetic User Persona Definitions for Research Simulation.
Models heterogeneous human behavior using psychology-grounded parameters:
- Baseline Motivation (Self-Determination Theory)
- Consistency / Conscientiousness (Big Five personality trait)
- Difficulty Sensitivity (Flow Theory / Yerkes-Dodson law)
- Fatigue Sensitivity (Impulse-Response / Physical & Cognitive depletion)
- Habituation Rate (Decay/stabilization of novel reward impact)
- Time-of-day preference (Circadian rhythm alignment)
"""
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List


@dataclass
class UserPersona:
    name: str
    description: str
    baseline_motivation: float  # [0.1, 0.9]
    consistency: float  # [0.1, 0.95]
    difficulty_sensitivity: float  # higher = misses hard quests more frequently
    fatigue_sensitivity: float  # higher = completion drops sharply when fatigued
    habituation_rate: float  # [0.01, 0.20] decay in extrinsic reward responsiveness
    preferred_slot: str  # 'morning', 'afternoon', 'evening', 'night'
    slot_sensitivity: float = 0.35  # penalty if quest scheduled out-of-preference
    streak_sensitivity: float = 0.25  # loss aversion / streak preservation bonus
    noise_std: float = 0.15  # stochastic daily noise

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# Archetypal synthetic cohorts representing student & adult user distributions
PRESET_PERSONAS: Dict[str, UserPersona] = {
    "disciplined_achiever": UserPersona(
        name="disciplined_achiever",
        description="High intrinsic motivation, strong consistency, resilient to difficulty.",
        baseline_motivation=0.82,
        consistency=0.88,
        difficulty_sensitivity=0.45,
        fatigue_sensitivity=0.30,
        habituation_rate=0.03,
        preferred_slot="morning",
        slot_sensitivity=0.20,
        streak_sensitivity=0.40,
        noise_std=0.08,
    ),
    "inconsistent_student": UserPersona(
        name="inconsistent_student",
        description="Moderate motivation with high variance; sensitive to schedule friction.",
        baseline_motivation=0.55,
        consistency=0.42,
        difficulty_sensitivity=1.10,
        fatigue_sensitivity=0.85,
        habituation_rate=0.08,
        preferred_slot="afternoon",
        slot_sensitivity=0.50,
        streak_sensitivity=0.20,
        noise_std=0.22,
    ),
    "burnout_prone_striver": UserPersona(
        name="burnout_prone_striver",
        description="High initial motivation, takes on high difficulty, rapidly depletes when fatigued.",
        baseline_motivation=0.85,
        consistency=0.65,
        difficulty_sensitivity=0.70,
        fatigue_sensitivity=1.60,
        habituation_rate=0.12,
        preferred_slot="morning",
        slot_sensitivity=0.30,
        streak_sensitivity=0.50,
        noise_std=0.18,
    ),
    "casual_explorer": UserPersona(
        name="casual_explorer",
        description="Low baseline motivation, prefers easy quests; drops off when difficulty increases.",
        baseline_motivation=0.40,
        consistency=0.35,
        difficulty_sensitivity=1.40,
        fatigue_sensitivity=0.60,
        habituation_rate=0.05,
        preferred_slot="evening",
        slot_sensitivity=0.35,
        streak_sensitivity=0.15,
        noise_std=0.15,
    ),
    "night_owl_specialist": UserPersona(
        name="night_owl_specialist",
        description="Sharp time-of-day preference; highly productive at night, poor in morning.",
        baseline_motivation=0.68,
        consistency=0.60,
        difficulty_sensitivity=0.65,
        fatigue_sensitivity=0.50,
        habituation_rate=0.04,
        preferred_slot="night",
        slot_sensitivity=0.80,
        streak_sensitivity=0.30,
        noise_std=0.12,
    ),
}


def get_persona(name: str) -> UserPersona:
    if name not in PRESET_PERSONAS:
        raise ValueError(f"Unknown persona '{name}'. Available: {list(PRESET_PERSONAS.keys())}")
    return PRESET_PERSONAS[name]
