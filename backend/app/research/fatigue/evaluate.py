"""
Simulation Evaluation for Fitness-Fatigue Modeling.
Compares:
1. Ground-truth parameter recovery under noise and sparse testing
2. Fixed-level prescription vs Fatigue-aware adaptive prescription
Generates statistical comparison CSV and visualization figures.
"""
from pathlib import Path
from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app.research.fatigue.banister import (
    banister_impulse_response,
    compute_ewma_metrics,
)
from app.research.fatigue.optimizer import fit_banister_model
from app.research.fatigue.prescription import prescribe_adaptive_workout


def simulate_athlete_trajectory(
    n_days: int = 60,
    true_params: Tuple[float, float, float, float, float] = (100.0, 1.0, 42.0, 2.0, 7.0),
    adaptive: bool = True,
    seed: int = 42,
) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    p0, k1, tau1, k2, tau2 = true_params

    loads = np.zeros(n_days, dtype=float)
    performances = np.full(n_days, np.nan, dtype=float)
    actions = []
    tsb_history = []
    acwr_history = []
    overreaching_days = 0

    # Running EWMA state
    curr_ctl = 20.0
    curr_atl = 20.0
    decay_ctl = np.exp(-1.0 / 42.0)
    decay_atl = np.exp(-1.0 / 7.0)

    for day in range(n_days):
        tsb = curr_ctl - curr_atl
        acwr = curr_atl / max(curr_ctl, 1.0)
        tsb_history.append(tsb)
        acwr_history.append(acwr)

        if tsb < -25.0 or acwr > 1.5:
            overreaching_days += 1

        if adaptive:
            rx = prescribe_adaptive_workout(
                fitness_level="intermediate",
                available_duration=35,
                tsb=tsb,
                acwr=acwr,
                streak_len=day,
            )
            act = rx["action"]
            actions.append(act)

            if act == "REST":
                load = 0.0
            elif act == "DELOAD":
                load = float(rng.normal(120.0, 15.0))
            elif act == "MAINTAIN":
                load = float(rng.normal(210.0, 25.0))
            else:  # PROGRESS
                load = float(rng.normal(280.0, 30.0))
        else:
            # Fixed prescription: intermediate workout assigned regardless of fatigue
            actions.append("FIXED")
            # 15% random rest day
            if rng.random() < 0.15:
                load = 0.0
            else:
                load = float(rng.normal(260.0, 30.0))

        load = max(0.0, load)
        loads[day] = load

        # Update EWMA
        curr_ctl = curr_ctl * decay_ctl + load * (1.0 - decay_ctl)
        curr_atl = curr_atl * decay_atl + load * (1.0 - decay_atl)

        # Performance test occurs weekly (Day 7, 14, 21...) with measurement noise
        if (day + 1) % 7 == 0:
            true_perf = banister_impulse_response(loads[:day + 1], p0, k1, tau1, k2, tau2)[-1]
            obs_perf = true_perf + float(rng.normal(0.0, 3.5))
            performances[day] = obs_perf

    final_true_perf = banister_impulse_response(loads, p0, k1, tau1, k2, tau2)[-1]

    return {
        "loads": loads,
        "performances": performances,
        "actions": actions,
        "tsb": np.array(tsb_history),
        "acwr": np.array(acwr_history),
        "total_load": float(np.sum(loads)),
        "overreaching_days": overreaching_days,
        "final_performance": float(final_true_perf),
    }


def run_fatigue_evaluation(
    n_seeds: int = 15,
    output_dir: str = "research/results",
) -> Dict[str, Any]:
    out_path = Path(output_dir)
    fig_path = out_path / "figures"
    out_path.mkdir(parents=True, exist_ok=True)
    fig_path.mkdir(parents=True, exist_ok=True)

    true_params = (100.0, 1.0, 42.0, 2.0, 7.0)
    param_errors = []
    ci_coverage = {k: 0 for k in ["p0", "k1", "tau1", "k2", "tau2"]}

    # 1. Parameter Recovery Experiment
    for s in range(n_seeds):
        traj = simulate_athlete_trajectory(n_days=60, true_params=true_params, adaptive=True, seed=100 + s)
        fit_res = fit_banister_model(traj["loads"], traj["performances"], n_restarts=4, n_boot=30, seed=100 + s)
        if fit_res["status"] == "success":
            est = fit_res["params"]
            param_errors.append([
                abs(est["p0"] - true_params[0]),
                abs(est["k1"] - true_params[1]),
                abs(est["tau1"] - true_params[2]),
                abs(est["k2"] - true_params[3]),
                abs(est["tau2"] - true_params[4]),
            ])
            for idx, k in enumerate(["p0", "k1", "tau1", "k2", "tau2"]):
                low, high = fit_res["bootstrap_ci"][k]
                if low <= true_params[idx] <= high:
                    ci_coverage[k] += 1

    mean_mae = np.mean(param_errors, axis=0) if param_errors else [0]*5
    coverage_rate = {k: round(v / max(len(param_errors), 1), 2) for k, v in ci_coverage.items()}

    # 2. Comparative Policy Evaluation (Fixed vs Adaptive)
    fixed_loads, adapt_loads = [], []
    fixed_overreach, adapt_overreach = [], []
    fixed_perf, adapt_perf = [], []

    for s in range(n_seeds):
        fixed_res = simulate_athlete_trajectory(n_days=60, true_params=true_params, adaptive=False, seed=500 + s)
        adapt_res = simulate_athlete_trajectory(n_days=60, true_params=true_params, adaptive=True, seed=500 + s)

        fixed_loads.append(fixed_res["total_load"])
        adapt_loads.append(adapt_res["total_load"])
        fixed_overreach.append(fixed_res["overreaching_days"])
        adapt_overreach.append(adapt_res["overreaching_days"])
        fixed_perf.append(fixed_res["final_performance"])
        adapt_perf.append(adapt_res["final_performance"])

    comp_df = pd.DataFrame({
        "metric": ["Total Load Accumulated", "Overreaching Days (Danger Zone)", "Final Performance"],
        "fixed_mean": [np.mean(fixed_loads), np.mean(fixed_overreach), np.mean(fixed_perf)],
        "fixed_std": [np.std(fixed_loads), np.std(fixed_overreach), np.std(fixed_perf)],
        "adaptive_mean": [np.mean(adapt_loads), np.mean(adapt_overreach), np.mean(adapt_perf)],
        "adaptive_std": [np.std(adapt_loads), np.std(adapt_overreach), np.std(adapt_perf)],
    })
    comp_file = out_path / "phase1_fatigue_comparison.csv"
    comp_df.to_csv(comp_file, index=False)

    # 3. Visualization: Fixed vs Adaptive Overreaching & Readiness
    sample_fixed = simulate_athlete_trajectory(n_days=60, adaptive=False, seed=42)
    sample_adapt = simulate_athlete_trajectory(n_days=60, adaptive=True, seed=42)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, dpi=150)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    days_x = np.arange(1, 61)
    # Top: Fixed
    ax1.plot(days_x, sample_fixed["tsb"], color="#EF4444", label="Fixed Level TSB (Readiness)", lw=1.8)
    ax1.axhline(0, color="gray", linestyle="--", alpha=0.5)
    ax1.axhline(-25, color="#EF4444", linestyle=":", label="High Fatigue Threshold (-25)")
    ax1.set_title("Fixed-Calibration Regime: Chronic Overreaching Spikes", fontsize=11, fontweight="bold")
    ax1.set_ylabel("TSB (Readiness)")
    ax1.legend(loc="lower left", fontsize=8)

    # Bottom: Adaptive
    ax2.plot(days_x, sample_adapt["tsb"], color="#00F0FF", label="Adaptive Fatigue TSB", lw=1.8)
    ax2.axhline(0, color="gray", linestyle="--", alpha=0.5)
    ax2.axhline(-25, color="#EF4444", linestyle=":", label="High Fatigue Threshold (-25)")
    ax2.set_title("Adaptive Fatigue Regime: Deloads Protect Readiness & Consistency", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Simulation Day")
    ax2.set_ylabel("TSB (Readiness)")
    ax2.legend(loc="lower left", fontsize=8)

    plt.tight_layout()
    fig_dest = fig_path / "phase1_fixed_vs_adaptive.png"
    plt.savefig(fig_dest)
    plt.close()

    print(f"[PHASE 1 COMPLETE] Fatigue evaluation written to {out_path}")
    return {
        "param_mae": {k: round(float(m), 3) for k, m in zip(["p0", "k1", "tau1", "k2", "tau2"], mean_mae)},
        "ci_coverage": coverage_rate,
        "comparison_table": comp_df.to_dict(orient="records"),
        "figure": str(fig_dest),
    }


if __name__ == "__main__":
    run_fatigue_evaluation()
