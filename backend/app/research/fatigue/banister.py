"""
Fitness-Fatigue Impulse-Response Modeling (Banister Model & EWMA Monitoring).
Implements:
1. Banister TRIMP & Session-RPE Workload Quantification
2. Exploratory Cognitive Load Quantification
3. Two-component Banister Impulse-Response Model: p(t) = p0 + k1*fitness - k2*fatigue
4. Continuous monitoring metrics: CTL (42d), ATL (7d), TSB (readiness), and ACWR
"""
from typing import Dict, Any, List, Optional, Tuple
import numpy as np


def calculate_session_load(
    duration_minutes: float,
    rpe: float,
    hr_avg: Optional[float] = None,
    hr_max: Optional[float] = None,
    hr_rest: Optional[float] = None,
    is_female: bool = False,
) -> float:
    """
    Computes physical training impulse (load).
    By default uses Foster's Session-RPE method (duration * RPE).
    If heart rate telemetry is provided, computes Banister TRIMP:
        TRIMP = duration * Delta_HR * y
        where y = 0.64 * exp(1.92 * Delta_HR) for males (0.86 * exp(1.67 * Delta_HR) for females).
    """
    duration = max(float(duration_minutes), 1.0)
    rpe_clamped = float(np.clip(rpe, 1.0, 10.0))

    if hr_avg and hr_max and hr_rest and hr_max > hr_rest:
        delta_hr = float(np.clip((hr_avg - hr_rest) / (hr_max - hr_rest), 0.0, 1.0))
        if is_female:
            y = 0.86 * np.exp(1.67 * delta_hr)
        else:
            y = 0.64 * np.exp(1.92 * delta_hr)
        return float(round(duration * delta_hr * y, 2))

    # Standard session-RPE load
    return float(round(duration * rpe_clamped, 2))


def calculate_cognitive_load(duration_minutes: float, effort_rating: float) -> float:
    """
    Exploratory metric for non-physical deep work/study quests.
    Clearly labeled exploratory in telemetry and reporting.
    """
    duration = max(float(duration_minutes), 1.0)
    effort = float(np.clip(effort_rating, 1.0, 10.0))
    return float(round(duration * effort, 2))


def banister_impulse_response(
    loads: np.ndarray,
    p0: float = 100.0,
    k1: float = 1.0,
    tau1: float = 42.0,
    k2: float = 2.0,
    tau2: float = 7.0,
) -> np.ndarray:
    """
    Computes performance trajectory p(t) across time using Banister's 2-component model:
        p(t) = p0 + k1 * sum_{s < t} w(s)*exp(-(t-s)/tau1) - k2 * sum_{s < t} w(s)*exp(-(t-s)/tau2)
    where:
        tau1: fitness decay time constant (typically ~40-50 days)
        tau2: fatigue decay time constant (typically ~5-15 days, tau2 < tau1)
        k1: fitness magnitude factor
        k2: fatigue magnitude factor (typically k2 > k1, fatigue has stronger acute impact)
    """
    n_days = len(loads)
    performance = np.zeros(n_days, dtype=float)

    fitness = 0.0
    fatigue = 0.0
    decay_fit = np.exp(-1.0 / max(tau1, 1e-4))
    decay_fat = np.exp(-1.0 / max(tau2, 1e-4))

    for t in range(n_days):
        performance[t] = p0 + (k1 * fitness) - (k2 * fatigue)
        w_t = loads[t]
        fitness = fitness * decay_fit + w_t
        fatigue = fatigue * decay_fat + w_t

    return performance


def compute_ewma_metrics(
    daily_loads: List[float],
    ctl_tau: float = 42.0,
    atl_tau: float = 7.0,
) -> Dict[str, List[float]]:
    """
    Computes EWMA fitness-fatigue monitoring metrics:
    - CTL (Chronic Training Load, 42-day EWMA): proxy for sustained fitness
    - ATL (Acute Training Load, 7-day EWMA): proxy for short-term fatigue
    - TSB (Training Stress Balance) = CTL - ATL: readiness indicator
    - ACWR (Acute:Chronic Workload Ratio) = ATL / CTL: reported metric
      (Note: ACWR debate in literature: Lolli et al. 2017, Impellizzeri et al. 2020).
    """
    if not daily_loads:
        return {"ctl": [], "atl": [], "tsb": [], "acwr": []}

    decay_ctl = np.exp(-1.0 / max(ctl_tau, 1e-4))
    decay_atl = np.exp(-1.0 / max(atl_tau, 1e-4))

    ctl_arr = []
    atl_arr = []
    tsb_arr = []
    acwr_arr = []

    curr_ctl = 0.0
    curr_atl = 0.0

    for w in daily_loads:
        curr_ctl = curr_ctl * decay_ctl + w * (1.0 - decay_ctl)
        curr_atl = curr_atl * decay_atl + w * (1.0 - decay_atl)
        curr_tsb = curr_ctl - curr_atl
        curr_acwr = curr_atl / max(curr_ctl, 1.0)

        ctl_arr.append(float(round(curr_ctl, 2)))
        atl_arr.append(float(round(curr_atl, 2)))
        tsb_arr.append(float(round(curr_tsb, 2)))
        acwr_arr.append(float(round(curr_acwr, 2)))

    return {
        "ctl": ctl_arr,
        "atl": atl_arr,
        "tsb": tsb_arr,
        "acwr": acwr_arr,
    }
