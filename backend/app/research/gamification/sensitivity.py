"""
Global Sensitivity Analysis of Gamification Parameters via SALib.

Decomposes the variance of user retention and task completion into:
- First-order sensitivity indices (S1): direct effect of individual parameter
- Total-order sensitivity indices (ST): total effect including all higher-order interactions
"""
from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd
from SALib.sample import sobol as sample_sobol
from SALib.analyze import sobol as analyze_sobol

from app.research.gamification.abm_model import GamificationModel, AgentConfig


SOBOL_PROBLEM = {
    "num_vars": 5,
    "names": [
        "base_motivation",
        "goal_gradient_gamma",
        "grind_fatigue_eta",
        "patience_threshold_tau",
        "attrition_threshold",
    ],
    "bounds": [
        [0.40, 0.80],   # base_motivation
        [0.10, 1.20],   # goal_gradient_gamma
        [0.01, 0.10],   # grind_fatigue_eta
        [4.0, 10.0],    # patience_threshold_tau (days)
        [0.10, 0.30],   # attrition_threshold
    ],
}


def run_sobol_sensitivity_analysis(
    curve_name: str = "polynomial",
    n_samples: int = 32,
    sim_days: int = 45,
    n_agents: int = 25,
    seed_base: int = 101,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Executes Sobol global sensitivity analysis across Saltelli samples.
    Total model runs: n_samples * (2 * num_vars + 2).
    """
    param_values = sample_sobol.sample(SOBOL_PROBLEM, n_samples, calc_second_order=False)
    n_runs = len(param_values)

    retention_outputs = np.zeros(n_runs)
    quests_outputs = np.zeros(n_runs)

    for i, params in enumerate(param_values):
        config = AgentConfig(
            base_motivation=float(params[0]),
            goal_gradient_gamma=float(params[1]),
            grind_fatigue_eta=float(params[2]),
            patience_threshold_tau=int(round(params[3])),
            attrition_threshold=float(params[4]),
        )
        sim = GamificationModel(
            curve_name=curve_name,
            n_agents=n_agents,
            days=sim_days,
            config=config,
            seed=seed_base + i,
        )
        df_hist = sim.run_model()
        final_retention = float(df_hist["retention_rate"].iloc[-1])
        final_quests = float(df_hist["mean_quests"].iloc[-1])

        retention_outputs[i] = final_retention
        quests_outputs[i] = final_quests

    # Analyze Sobol indices
    si_retention = analyze_sobol.analyze(SOBOL_PROBLEM, retention_outputs, calc_second_order=False, print_to_console=False)
    si_quests = analyze_sobol.analyze(SOBOL_PROBLEM, quests_outputs, calc_second_order=False, print_to_console=False)

    results = []
    for idx, name in enumerate(SOBOL_PROBLEM["names"]):
        results.append({
            "parameter": name,
            "bound_lower": SOBOL_PROBLEM["bounds"][idx][0],
            "bound_upper": SOBOL_PROBLEM["bounds"][idx][1],
            "retention_S1": float(si_retention["S1"][idx]),
            "retention_ST": float(si_retention["ST"][idx]),
            "retention_ST_conf": float(si_retention["ST_conf"][idx]),
            "quests_S1": float(si_quests["S1"][idx]),
            "quests_ST": float(si_quests["ST"][idx]),
            "quests_ST_conf": float(si_quests["ST_conf"][idx]),
        })

    summary_df = pd.DataFrame(results)
    return summary_df, {"si_retention": si_retention, "si_quests": si_quests}
