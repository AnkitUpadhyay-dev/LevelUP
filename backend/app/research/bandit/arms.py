"""
Action Arm Definitions for Contextual Bandit Quest Assignment.
Defines the discrete action space:
Difficulty tier {easy, medium, hard} x Time slot {morning, afternoon, evening}.
Total: 9 arms (0 to 8).
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class BanditArm:
    arm_id: int
    difficulty_name: str  # 'easy', 'medium', 'hard'
    difficulty_level: int  # 1, 2, or 3
    time_slot: str  # 'morning', 'afternoon', 'evening'
    default_duration: int  # minutes
    base_xp: int


# Standard 9-arm factorial action space
ARMS: List[BanditArm] = [
    BanditArm(0, "easy", 1, "morning", 20, 35),
    BanditArm(1, "easy", 1, "afternoon", 20, 35),
    BanditArm(2, "easy", 1, "evening", 20, 35),
    BanditArm(3, "medium", 2, "morning", 30, 55),
    BanditArm(4, "medium", 2, "afternoon", 30, 55),
    BanditArm(5, "medium", 2, "evening", 30, 55),
    BanditArm(6, "hard", 3, "morning", 45, 90),
    BanditArm(7, "hard", 3, "afternoon", 45, 90),
    BanditArm(8, "hard", 3, "evening", 45, 90),
]

ARM_MAP: Dict[int, BanditArm] = {arm.arm_id: arm for arm in ARMS}
N_ARMS: int = len(ARMS)


def get_arm(arm_id: int) -> BanditArm:
    if arm_id not in ARM_MAP:
        raise ValueError(f"Invalid arm_id {arm_id}. Valid: 0 to {N_ARMS - 1}")
    return ARM_MAP[arm_id]
