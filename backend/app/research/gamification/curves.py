"""
Progression Curve Families and Normalization.

Implements 5 progression architectures:
1. Polynomial (Production LevelUP: floor(100 * L^1.5))
2. Linear (a * L)
3. Exponential (a * b^L)
4. Sigmoid / Logistic S-Curve (a / (1 + exp(-c*(L - L0))) + b0)
5. Flat / Points-Only (Uniform XP milestones)

CRITICAL EXPERIMENTAL NORMALIZATION:
All curves are strictly normalized so that the total cumulative XP required
to reach Level 50 is bitwise identical across all 5 architectures.
This isolates the psychological pacing / difficulty distribution from total grinding length.
"""
from __future__ import annotations

from typing import Dict, Any, List, Tuple, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    import pandas as pd


MAX_LEVEL = 50


def compute_baseline_target_xp(max_level: int = MAX_LEVEL) -> int:
    """Computes total XP to reach max_level using production LevelUP formula: floor(100 * L^1.5)."""
    return sum(int(np.floor(100.0 * (L ** 1.5))) for L in range(1, max_level + 1))


# Total target cumulative XP for Level 50
TOTAL_TARGET_XP = compute_baseline_target_xp(MAX_LEVEL)


def raw_polynomial_step(level: int) -> float:
    return float(level ** 1.5)


def raw_linear_step(level: int) -> float:
    return float(level)


def raw_exponential_step(level: int, base: float = 1.085) -> float:
    return float(base ** level)


def raw_sigmoid_step(level: int, k: float = 0.16, L0: float = 25.0) -> float:
    return float(1.0 / (1.0 + np.exp(-k * (level - L0))) + 0.12)


def raw_flat_step(level: int) -> float:
    return 1.0


RAW_CURVES = {
    "polynomial": raw_polynomial_step,
    "linear": raw_linear_step,
    "exponential": raw_exponential_step,
    "sigmoid": raw_sigmoid_step,
    "flat": raw_flat_step,
}


class NormalizedCurveFamily:
    """
    Manages calibrated progression curves where sum_{L=1}^{50} XP(L) = TOTAL_TARGET_XP.
    """

    def __init__(self, target_xp: int = TOTAL_TARGET_XP, max_level: int = MAX_LEVEL):
        self.target_xp = target_xp
        self.max_level = max_level
        self.step_xp_table: Dict[str, List[int]] = {}
        self.cumulative_xp_table: Dict[str, List[int]] = {}

        self._calibrate_curves()

    def _calibrate_curves(self) -> None:
        for name, fn in RAW_CURVES.items():
            raw_steps = [fn(L) for L in range(1, self.max_level + 1)]
            raw_sum = sum(raw_steps)
            scale = self.target_xp / raw_sum

            scaled_steps = [max(10, int(round(s * scale))) for s in raw_steps]
            # Exact sum calibration on final step to avoid 1-xp rounding drift
            diff = self.target_xp - sum(scaled_steps)
            scaled_steps[-1] += diff

            cum = []
            curr = 0
            for s in scaled_steps:
                curr += s
                cum.append(curr)

            self.step_xp_table[name] = scaled_steps
            self.cumulative_xp_table[name] = cum

    def get_step_xp(self, curve_name: str, level: int) -> int:
        if curve_name not in self.step_xp_table:
            curve_name = "polynomial"
        clamped_level = max(1, min(level, self.max_level))
        return self.step_xp_table[curve_name][clamped_level - 1]

    def get_cumulative_xp(self, curve_name: str, level: int) -> int:
        if curve_name not in self.cumulative_xp_table:
            curve_name = "polynomial"
        clamped_level = max(1, min(level, self.max_level))
        return self.cumulative_xp_table[curve_name][clamped_level - 1]

    def get_level_state(
        self,
        curve_name: str,
        total_xp: float,
    ) -> Tuple[int, int, int, float]:
        """
        Given cumulative XP earned, returns:
        (current_level, xp_into_current_level, xp_needed_for_next_level, progress_fraction)
        """
        cum_table = self.cumulative_xp_table.get(curve_name, self.cumulative_xp_table["polynomial"])
        step_table = self.step_xp_table.get(curve_name, self.step_xp_table["polynomial"])

        if total_xp >= cum_table[-1]:
            # Max level achieved
            return self.max_level, step_table[-1], step_table[-1], 1.0

        prev_cum = 0
        for lvl_idx, cum_val in enumerate(cum_table):
            level = lvl_idx + 1
            if total_xp < cum_val:
                xp_in_level = int(total_xp - prev_cum)
                step_req = step_table[lvl_idx]
                frac = float(xp_in_level / max(1, step_req))
                return level, xp_in_level, step_req, float(np.clip(frac, 0.0, 1.0))
            prev_cum = cum_val

        return self.max_level, 0, 0, 1.0

    def to_dataframe(self) -> pd.DataFrame:
        """Exports all curves into a tidy comparison DataFrame."""
        import pandas as pd
        rows = []
        for L in range(1, self.max_level + 1):
            row = {"level": L}
            for name in self.step_xp_table.keys():
                row[f"{name}_step"] = self.step_xp_table[name][L - 1]
                row[f"{name}_cumulative"] = self.cumulative_xp_table[name][L - 1]
            rows.append(row)
        return pd.DataFrame(rows)


# Global singleton instance for app-wide calibration
GLOBAL_CURVES = NormalizedCurveFamily()
