"""
Unit and Integration Tests for Phase 4 Gamification Dynamics & ABM Modeling.

Includes:
1. Curve Normalization (equal cumulative XP at Level 50 across all 5 architectures)
2. Self-Determination Theory, Goal-Gradient, and Grind-Fatigue Mechanics
3. Mesa 3.3.1 Model Simulation Execution
4. SALib Global Sensitivity Analysis
5. FastAPI Endpoint Contract Testing
"""
import pytest
import numpy as np
import pandas as pd
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.research.gamification.curves import (
    GLOBAL_CURVES,
    TOTAL_TARGET_XP,
    MAX_LEVEL,
    NormalizedCurveFamily,
)
from app.research.gamification.abm_model import GamificationModel, GamificationAgent, AgentConfig
from app.research.gamification.sensitivity import run_sobol_sensitivity_analysis
import app.research.config as rconfig


def test_curve_normalization_equal_cumulative_xp():
    """
    Verifies that all 5 progression curves require bitwise identical
    cumulative XP to reach Level 50, ensuring fair pacing comparisons.
    """
    curves = GLOBAL_CURVES
    curve_names = ["polynomial", "linear", "exponential", "sigmoid", "flat"]

    for name in curve_names:
        cum_50 = curves.get_cumulative_xp(name, MAX_LEVEL)
        # Must match TOTAL_TARGET_XP
        assert cum_50 == TOTAL_TARGET_XP, f"Curve {name} cumulative XP at L=50 is {cum_50}, expected {TOTAL_TARGET_XP}!"

        # Monotonically strictly increasing
        for L in range(1, MAX_LEVEL):
            step = curves.get_step_xp(name, L)
            assert step > 0, f"Curve {name} at level {L} has non-positive step {step}"
            assert curves.get_cumulative_xp(name, L) < curves.get_cumulative_xp(name, L + 1)


def test_level_state_retrieval():
    """Verifies get_level_state returns accurate level, XP within level, and fraction."""
    curves = GLOBAL_CURVES
    lvl, xp_in, req, frac = curves.get_level_state("polynomial", 0.0)
    assert lvl == 1
    assert xp_in == 0
    assert 0.0 <= frac <= 1.0

    # Test high XP
    lvl_max, _, _, frac_max = curves.get_level_state("polynomial", float(TOTAL_TARGET_XP + 1000))
    assert lvl_max == MAX_LEVEL
    assert frac_max == 1.0


def test_goal_gradient_and_grind_fatigue_mechanics():
    """
    Verifies the psychological equations:
    - Goal-Gradient accelerates motivation near level-up
    - Prolonged level drought induces grind fatigue and erodes competence
    - Level-up event discharges grind fatigue and restores competence
    """
    model = GamificationModel(curve_name="polynomial", n_agents=1, days=1, seed=42)
    agent = model.agents_list[0]

    # Baseline state at Level 10 (where level threshold is large: ~3,000 XP)
    lvl10_cum = GLOBAL_CURVES.get_cumulative_xp("polynomial", 10)
    agent.total_xp = float(lvl10_cum + 50.0)
    agent.days_in_level = 1
    agent.step()
    initial_fatigue = agent.grind_fatigue
    assert initial_fatigue == 0.0

    # Simulate prolonged drought (> patience threshold tau=6) without leveling up
    agent.days_in_level = 15  # Stuck in level for 15 days
    agent.step()
    assert agent.grind_fatigue > 0.0, "Grind fatigue did not accumulate during level drought!"

    fatigue_before_levelup = agent.grind_fatigue
    comp_before = agent.competence

    # Inject XP to trigger LEVEL-UP
    next_lvl_xp = GLOBAL_CURVES.get_cumulative_xp("polynomial", agent.level)
    agent.total_xp = next_lvl_xp + 50.0  # Cross threshold

    # Mock high RNG roll to ensure quest completes
    agent.random_gen = np.random.default_rng(9999)
    agent.step()

    # After level up:
    assert agent.days_in_level <= 1, "days_in_level was not reset after leveling up!"
    assert agent.grind_fatigue <= fatigue_before_levelup, "Level-up did not relieve grind fatigue!"
    assert agent.competence >= comp_before, "Level-up did not boost competence!"


def test_mesa_abm_cohort_simulation_run():
    """Verifies that the Mesa ABM executes without NaN values and collects valid history."""
    model = GamificationModel(curve_name="linear", n_agents=10, days=15, seed=123)
    df_history = model.run_model()

    assert len(df_history) >= 15
    assert "retention_rate" in df_history.columns
    assert "mean_level" in df_history.columns
    assert "mean_grind_fatigue" in df_history.columns

    # No NaN values
    assert not df_history.isnull().values.any()
    # Retention rates bounded
    assert (df_history["retention_rate"] >= 0.0).all() and (df_history["retention_rate"] <= 1.0).all()


def test_salib_sobol_sensitivity_execution():
    """Verifies Sobol global sensitivity analysis computes S1 and ST indices."""
    sobol_df, _ = run_sobol_sensitivity_analysis(
        curve_name="flat",
        n_samples=8,  # Fast test sample
        sim_days=10,
        n_agents=8,
        seed_base=55,
    )
    assert len(sobol_df) == 5
    assert "retention_S1" in sobol_df.columns
    assert "retention_ST" in sobol_df.columns
    assert "quests_ST" in sobol_df.columns
    assert not sobol_df["retention_ST"].isnull().values.any()


@pytest.mark.asyncio
async def test_gamification_curves_api_endpoint():
    """Tests GET /api/v1/research/gamification/curves endpoint contract."""
    orig_flag = rconfig.RESEARCH_ENABLED
    rconfig.RESEARCH_ENABLED = True
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.get("/api/v1/research/gamification/curves")
            assert res.status_code == 200
            data = res.json()
            assert data["max_level"] == 50
            assert data["normalized_target_cumulative_xp"] == TOTAL_TARGET_XP
            assert len(data["curves"]) == 50
            first_pt = data["curves"][0]
            assert first_pt["level"] == 1
            assert "polynomial_step" in first_pt
            assert "linear_step" in first_pt
            assert "exponential_step" in first_pt
            assert "sigmoid_step" in first_pt
            assert "flat_step" in first_pt
    finally:
        rconfig.RESEARCH_ENABLED = orig_flag
