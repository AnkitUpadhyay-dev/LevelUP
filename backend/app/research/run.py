"""
Experiment Runner CLI for Adaptive Gamification Simulations.
Executes reproducible factorial experiments across:
N Seeds x Personas x Policies.
Records environment metadata, git commit hash, seeds, and statistical CIs.
Usage:
    python -m app.research.run --days 30 --seeds 10
"""
import os
import sys
import json
import argparse
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for headless CLI
import matplotlib.pyplot as plt

from app.research.simulation.persona import PRESET_PERSONAS, get_persona
from app.research.simulation.simulator import UserSimulator, QuestItem


def get_git_commit() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True
        )
        return res.stdout.strip()
    except Exception:
        return "git-unavailable"


def bootstrap_ci(data: np.ndarray, n_boot: int = 1000, alpha: float = 0.05) -> Dict[str, float]:
    """Computes non-parametric bootstrap 95% confidence interval for the mean."""
    if len(data) == 0:
        return {"mean": 0.0, "ci_lower": 0.0, "ci_upper": 0.0}
    rng = np.random.default_rng(12345)
    indices = rng.integers(0, len(data), size=(n_boot, len(data)))
    boot_means = np.mean(data[indices], axis=1)
    lower = float(np.percentile(boot_means, 100.0 * (alpha / 2.0)))
    upper = float(np.percentile(boot_means, 100.0 * (1.0 - alpha / 2.0)))
    return {
        "mean": float(np.mean(data)),
        "ci_lower": lower,
        "ci_upper": upper,
    }


def run_experiments(
    days: int = 30,
    seeds_count: int = 10,
    persona_names: List[str] = None,
    output_dir: str = "research/results",
) -> Dict[str, Any]:
    out_path = Path(output_dir)
    fig_path = out_path / "figures"
    out_path.mkdir(parents=True, exist_ok=True)
    fig_path.mkdir(parents=True, exist_ok=True)

    target_personas = persona_names or list(PRESET_PERSONAS.keys())
    all_trajectories = []
    summary_records = []

    print(f"[SIMULATION] Running: {len(target_personas)} personas x {seeds_count} seeds x {days} days")

    for p_name in target_personas:
        persona = get_persona(p_name)
        comp_rates = []
        max_streaks = []
        final_habits = []

        for s_idx in range(seeds_count):
            seed = 1000 + s_idx * 73
            sim = UserSimulator(persona=persona, seed=seed)
            sim_steps = sim.run_simulation(days=days)

            completed_count = sum(1 for step in sim_steps if step.completed)
            rate = completed_count / float(days)
            comp_rates.append(rate)
            max_streaks.append(max(step.current_streak for step in sim_steps))
            final_habits.append(sim_steps[-1].habit_strength)

            for step in sim_steps:
                all_trajectories.append({
                    "persona": p_name,
                    "seed": seed,
                    "day": step.day,
                    "difficulty": step.quest.difficulty,
                    "completed": int(step.completed),
                    "completion_prob": step.completion_prob,
                    "habit_strength": step.habit_strength,
                    "current_streak": step.current_streak,
                    "fatigue": step.fatigue_level,
                })

        # Calculate bootstrap CIs across seeds
        comp_ci = bootstrap_ci(np.array(comp_rates))
        streak_ci = bootstrap_ci(np.array(max_streaks))
        habit_ci = bootstrap_ci(np.array(final_habits))

        summary_records.append({
            "persona": p_name,
            "completion_rate_mean": comp_ci["mean"],
            "completion_rate_ci_lower": comp_ci["ci_lower"],
            "completion_rate_ci_upper": comp_ci["ci_upper"],
            "max_streak_mean": streak_ci["mean"],
            "max_streak_ci_lower": streak_ci["ci_lower"],
            "max_streak_ci_upper": streak_ci["ci_upper"],
            "final_habit_mean": habit_ci["mean"],
            "final_habit_ci_lower": habit_ci["ci_lower"],
            "final_habit_ci_upper": habit_ci["ci_upper"],
        })

    # Save detailed trajectory CSV
    df_traj = pd.DataFrame(all_trajectories)
    traj_file = out_path / "simulation_trajectories.csv"
    df_traj.to_csv(traj_file, index=False)

    # Save summary CSV
    df_summary = pd.DataFrame(summary_records)
    summary_file = out_path / "simulation_summary.csv"
    df_summary.to_csv(summary_file, index=False)

    # Generate benchmark plot
    plt.figure(figsize=(10, 5), dpi=150)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    
    x = np.arange(len(summary_records))
    means = [r["completion_rate_mean"] for r in summary_records]
    lowers = [r["completion_rate_mean"] - r["completion_rate_ci_lower"] for r in summary_records]
    uppers = [r["completion_rate_ci_upper"] - r["completion_rate_mean"] for r in summary_records]
    labels = [r["persona"].replace("_", "\n") for r in summary_records]

    plt.bar(x, means, yerr=[lowers, uppers], capsize=5, color="#00F0FF", edgecolor="#0B0F19", alpha=0.85)
    plt.xticks(x, labels, fontsize=9)
    plt.ylabel("Mean Completion Rate (with 95% Bootstrap CI)", fontsize=10)
    plt.title("Baseline Completion Rate across Personas (Phase 0 Foundation)", fontsize=12, fontweight="bold")
    plt.ylim(0, 1.05)
    plt.tight_layout()
    fig_dest = fig_path / "phase0_baseline_personas.png"
    plt.savefig(fig_dest)
    plt.close()

    # Metadata manifest
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "git_commit": get_git_commit(),
        "python_version": sys.version,
        "experiment_config": {
            "days": days,
            "seeds_count": seeds_count,
            "personas": target_personas,
        },
        "artifacts": {
            "trajectories_csv": str(traj_file),
            "summary_csv": str(summary_file),
            "figure_png": str(fig_dest),
        }
    }
    manifest_file = out_path / "experiment_manifest.json"
    with open(manifest_file, "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"[COMPLETE] Experiment finished. Outputs written to {out_path}")
    return manifest


def main():
    parser = argparse.ArgumentParser(description="LevelUP Research Simulation CLI")
    parser.add_argument("--days", type=int, default=30, help="Days to simulate per run")
    parser.add_argument("--seeds", type=int, default=10, help="Number of random seeds")
    parser.add_argument("--output-dir", type=str, default="research/results", help="Directory for results")
    args = parser.parse_args()

    run_experiments(days=args.days, seeds_count=args.seeds, output_dir=args.output_dir)


if __name__ == "__main__":
    main()
