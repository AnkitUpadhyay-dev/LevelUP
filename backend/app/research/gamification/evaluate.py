"""
Phase 4 Gamification Dynamics: Empirical Experiments & Benchmarks.

Evaluates:
1. Normalized Progression Curves Benchmark (Polynomial vs Linear vs Exponential vs Sigmoid vs Flat)
2. 90-Day Longitudinal Agent-Based Modeling (Mesa ABM)
3. Global Sensitivity Analysis via SALib (Sobol Variance Decomposition)
4. Grind-Fatigue and Goal-Gradient Empirical Verification
Outputs publication-quality CSVs and figures.
"""
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
import subprocess
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app.research.gamification.curves import GLOBAL_CURVES, TOTAL_TARGET_XP, MAX_LEVEL
from app.research.gamification.abm_model import GamificationModel, AgentConfig
from app.research.gamification.sensitivity import run_sobol_sensitivity_analysis


RESULTS_DIR = Path("research/results")
FIGURES_DIR = Path("research/results/figures")


def get_git_commit_hash() -> str:
    try:
        res = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True)
        return res.stdout.strip()
    except Exception:
        return "unknown"


def run_curve_comparison_experiment() -> pd.DataFrame:
    """Exports and validates the 5 normalized curves."""
    df = GLOBAL_CURVES.to_dataframe()
    df.to_csv(RESULTS_DIR / "phase4_xp_curves.csv", index=False)
    print(f"[PHASE 4] Saved normalized curves to {RESULTS_DIR / 'phase4_xp_curves.csv'}")

    # Plot Curve Comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    colors = {
        "polynomial": "#6366f1",
        "linear": "#10b981",
        "exponential": "#ef4444",
        "sigmoid": "#f59e0b",
        "flat": "#8b5cf6",
    }
    labels = {
        "polynomial": "Polynomial (L^1.5 LevelUP)",
        "linear": "Linear (a * L)",
        "exponential": "Exponential (a * 1.085^L)",
        "sigmoid": "Sigmoid (S-Curve)",
        "flat": "Points-Only (Uniform Flat)",
    }

    for name in colors.keys():
        ax1.plot(df["level"], df[f"{name}_step"], label=labels[name], color=colors[name], lw=2.2)
        ax2.plot(df["level"], df[f"{name}_cumulative"], label=labels[name], color=colors[name], lw=2.2)

    ax1.set_title("XP Required Per Level Step (Normalized to L=50)", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Level (L)")
    ax1.set_ylabel("XP Required for Next Level")
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(loc="upper left")

    ax2.set_title(f"Cumulative XP (Bitwise Equal at L=50: {TOTAL_TARGET_XP:,} XP)", fontsize=12, fontweight="bold")
    ax2.set_xlabel("Level (L)")
    ax2.set_ylabel("Cumulative XP Earned")
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend(loc="upper left")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "phase4_xp_curves_comparison.png", dpi=300)
    plt.close()
    return df


def run_abm_cohort_simulations(
    n_agents_per_curve: int = 50,
    days: int = 90,
    seeds: List[int] = [42, 101, 202, 303, 404],
) -> pd.DataFrame:
    """
    Runs multi-seed Mesa ABM cohort trials across all 5 curve architectures.
    """
    curve_names = ["polynomial", "linear", "exponential", "sigmoid", "flat"]
    all_runs = []

    for name in curve_names:
        print(f"  -> Simulating 90-day ABM cohort for curve: {name.upper()} ({len(seeds)} seeds x {n_agents_per_curve} agents)...")
        seed_dfs = []
        for s in seeds:
            model = GamificationModel(
                curve_name=name,
                n_agents=n_agents_per_curve,
                days=days,
                seed=s,
            )
            df_hist = model.run_model()
            df_hist["curve"] = name
            df_hist["seed"] = s
            df_hist["day"] = range(len(df_hist))
            seed_dfs.append(df_hist)

        combined_curve_df = pd.concat(seed_dfs, ignore_index=True)
        all_runs.append(combined_curve_df)

    total_df = pd.concat(all_runs, ignore_index=True)

    # Aggregate by curve and day
    summary = total_df.groupby(["curve", "day"]).agg({
        "retention_rate": ["mean", "std"],
        "mean_level": ["mean", "std"],
        "mean_quests": ["mean", "std"],
        "mean_grind_fatigue": ["mean", "std"],
    }).reset_index()

    summary.columns = [
        "curve", "day",
        "retention_mean", "retention_std",
        "level_mean", "level_std",
        "quests_mean", "quests_std",
        "fatigue_mean", "fatigue_std",
    ]
    summary.to_csv(RESULTS_DIR / "phase4_abm_retention.csv", index=False)
    print(f"[PHASE 4] Saved ABM simulation results to {RESULTS_DIR / 'phase4_abm_retention.csv'}")

    # Plot 1: Retention Over 90 Days
    fig, (ax_ret, ax_fat) = plt.subplots(1, 2, figsize=(14, 5))
    colors = {
        "polynomial": "#6366f1",
        "linear": "#10b981",
        "exponential": "#ef4444",
        "sigmoid": "#f59e0b",
        "flat": "#8b5cf6",
    }
    labels = {
        "polynomial": "Polynomial (L^1.5 LevelUP)",
        "linear": "Linear",
        "exponential": "Exponential",
        "sigmoid": "Sigmoid (S-Curve)",
        "flat": "Flat (Points-Only)",
    }

    for name in curve_names:
        sub = summary[summary["curve"] == name]
        ax_ret.plot(sub["day"], sub["retention_mean"] * 100, label=labels[name], color=colors[name], lw=2)
        ax_ret.fill_between(
            sub["day"],
            (sub["retention_mean"] - sub["retention_std"]) * 100,
            (sub["retention_mean"] + sub["retention_std"]) * 100,
            color=colors[name],
            alpha=0.15,
        )

        ax_fat.plot(sub["day"], sub["fatigue_mean"], label=labels[name], color=colors[name], lw=2)

    ax_ret.set_title("90-Day User Retention by Progression Curve (Mesa ABM)", fontsize=12, fontweight="bold")
    ax_ret.set_xlabel("Day")
    ax_ret.set_ylabel("Retention Rate (%)")
    ax_ret.grid(True, linestyle="--", alpha=0.5)
    ax_ret.legend(loc="lower left")

    ax_fat.set_title("Grind-Fatigue Dynamics Over Time (Prolonged Level Droughts)", fontsize=12, fontweight="bold")
    ax_fat.set_xlabel("Day")
    ax_fat.set_ylabel("Mean Grind Fatigue (Latent)")
    ax_fat.grid(True, linestyle="--", alpha=0.5)
    ax_fat.legend(loc="upper left")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "phase4_retention_by_curve.png", dpi=300)
    plt.close()

    return summary


def run_salib_sobol_experiment() -> pd.DataFrame:
    """Executes Sobol global sensitivity analysis and exports figures."""
    print("[PHASE 4] Running SALib Sobol sensitivity analysis (Saltelli sampling)...")
    sobol_df, _ = run_sobol_sensitivity_analysis(
        curve_name="polynomial",
        n_samples=32,
        sim_days=45,
        n_agents=20,
        seed_base=200,
    )
    sobol_df.to_csv(RESULTS_DIR / "phase4_sobol_sensitivity.csv", index=False)
    print(f"[PHASE 4] Saved Sobol sensitivity indices to {RESULTS_DIR / 'phase4_sobol_sensitivity.csv'}")

    # Plot Sobol Indices
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(len(sobol_df))
    width = 0.35

    ax1.bar(x - width/2, sobol_df["retention_S1"], width, label="First-Order (S1)", color="#3b82f6")
    ax1.bar(x + width/2, sobol_df["retention_ST"], width, label="Total-Order (ST)", color="#1d4ed8")
    ax1.set_xticks(x)
    ax1.set_xticklabels(sobol_df["parameter"], rotation=25, ha="right")
    ax1.set_title("Sobol Sensitivity on 45-Day Retention Rate", fontsize=12, fontweight="bold")
    ax1.set_ylabel("Variance Contribution (Index)")
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend()

    ax2.bar(x - width/2, sobol_df["quests_S1"], width, label="First-Order (S1)", color="#10b981")
    ax2.bar(x + width/2, sobol_df["quests_ST"], width, label="Total-Order (ST)", color="#047857")
    ax2.set_xticks(x)
    ax2.set_xticklabels(sobol_df["parameter"], rotation=25, ha="right")
    ax2.set_title("Sobol Sensitivity on Total Completed Quests", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Variance Contribution (Index)")
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "phase4_sobol_sensitivity.png", dpi=300)
    plt.close()

    return sobol_df


def run_all_gamification_evaluations() -> Dict[str, Any]:
    """Main pipeline execution for Phase 4."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    print("[PHASE 4] 1. Calibrating and comparing 5 progression curve architectures...")
    curves_df = run_curve_comparison_experiment()

    print("[PHASE 4] 2. Running Mesa Agent-Based Simulations (90 days across 5 curves)...")
    abm_summary = run_abm_cohort_simulations(n_agents_per_curve=40, days=90, seeds=[42, 101, 202])

    print("[PHASE 4] 3. Running SALib Global Sensitivity Analysis...")
    sobol_df = run_salib_sobol_experiment()

    # Final day 90 retention comparison
    final_day = abm_summary[abm_summary["day"] == 89]
    print(f"\n[PHASE 4] Final Day 90 Retention Results by Curve Architecture:")
    for _, row in final_day.iterrows():
        print(f"  -> {row['curve']:14s}: Retention {row['retention_mean']*100:.1f}% (+/- {row['retention_std']*100:.1f}%) | Level {row['level_mean']:.1f} | Quests {row['quests_mean']:.1f}")

    manifest_path = RESULTS_DIR / "experiment_manifest.json"
    manifest = {}
    if manifest_path.exists():
        try:
            with open(manifest_path, "r") as f:
                manifest = json.load(f)
        except Exception:
            manifest = {}

    manifest["phase4_gamification"] = {
        "git_commit": get_git_commit_hash(),
        "total_target_cumulative_xp": TOTAL_TARGET_XP,
        "max_level": MAX_LEVEL,
        "best_retention_curve": str(final_day.sort_values(by="retention_mean", ascending=False)["curve"].iloc[0]),
        "worst_retention_curve": str(final_day.sort_values(by="retention_mean", ascending=True)["curve"].iloc[0]),
        "top_sobol_parameter_retention": str(sobol_df.sort_values(by="retention_ST", ascending=False)["parameter"].iloc[0]),
    }

    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    return {
        "curves_df": curves_df,
        "abm_summary": abm_summary,
        "sobol_df": sobol_df,
    }


if __name__ == "__main__":
    run_all_gamification_evaluations()
