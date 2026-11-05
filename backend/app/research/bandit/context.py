"""
Context Feature Vector Construction for Contextual Bandits.
Transforms user telemetry, circadian timing, and Phase 1 fatigue readiness
into a normalized numerical context vector x in R^14.
"""
from typing import Dict, Any, Optional, List
import numpy as np

CONTEXT_DIM: int = 14
FEATURE_NAMES: List[str] = [
    "bias",
    "hour_sin",
    "hour_cos",
    "dow_sin",
    "dow_cos",
    "streak_norm",
    "comp_rate_7d",
    "yesterday_outcome",
    "assigned_today_norm",
    "level_norm",
    "int_attr_norm",
    "str_attr_norm",
    "disc_attr_norm",
    "readiness_tsb_norm",
]


def build_context_vector(
    hour: int = 9,
    day_of_week: int = 0,  # 0=Monday, 6=Sunday
    current_streak: int = 0,
    completion_rate_7d: float = 0.5,
    yesterday_outcome: int = 1,
    assigned_today: int = 0,
    user_level: int = 1,
    int_points: int = 10,
    str_points: int = 10,
    disc_points: int = 10,
    readiness_tsb: float = 0.0,
    include_fatigue: bool = True,
) -> np.ndarray:
    """
    Constructs a 14-dimensional feature vector.
    All components normalized to approximately [-1, 1] or [0, 1].
    """
    h_rad = 2.0 * np.pi * (hour % 24) / 24.0
    d_rad = 2.0 * np.pi * (day_of_week % 7) / 7.0

    tsb_norm = float(np.clip((readiness_tsb + 50.0) / 100.0, 0.0, 1.0)) if include_fatigue else 0.5

    x = np.array([
        1.0,  # 0: bias
        float(np.sin(h_rad)),  # 1: hour sin
        float(np.cos(h_rad)),  # 2: hour cos
        float(np.sin(d_rad)),  # 3: dow sin
        float(np.cos(d_rad)),  # 4: dow cos
        float(min(current_streak, 30) / 30.0),  # 5: streak
        float(np.clip(completion_rate_7d, 0.0, 1.0)),  # 6: 7d rate
        float(1.0 if yesterday_outcome else 0.0),  # 7: yesterday
        float(min(assigned_today, 5) / 5.0),  # 8: load today
        float(min(user_level, 50) / 50.0),  # 9: level
        float(min(int_points, 100) / 100.0),  # 10: INT
        float(min(str_points, 100) / 100.0),  # 11: STR
        float(min(disc_points, 100) / 100.0),  # 12: DISC
        tsb_norm,  # 13: Phase 1 TSB
    ], dtype=np.float64)

    return x


def context_to_dict(x: np.ndarray) -> Dict[str, float]:
    """Converts context vector to key-value map for JSON telemetry logging."""
    return {name: float(round(val, 4)) for name, val in zip(FEATURE_NAMES, x)}
