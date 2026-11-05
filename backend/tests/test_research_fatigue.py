import pytest
import numpy as np
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import engine, Base
from app.research.fatigue.banister import (
    calculate_session_load,
    calculate_cognitive_load,
    banister_impulse_response,
    compute_ewma_metrics,
)
from app.research.fatigue.optimizer import fit_banister_model, POPULATION_PRIORS
from app.research.fatigue.prescription import prescribe_adaptive_workout, SAFETY_DISCLAIMER


def test_session_load_and_trimp():
    # Session RPE: 30 min * 7 RPE = 210
    load_rpe = calculate_session_load(30.0, 7.0)
    assert load_rpe == 210.0

    # TRIMP with HR: duration 40m, avg 150, max 190, rest 60
    load_trimp = calculate_session_load(
        duration_minutes=40.0,
        rpe=7.0,
        hr_avg=150.0,
        hr_max=190.0,
        hr_rest=60.0,
        is_female=False
    )
    assert load_trimp > 0.0
    assert isinstance(load_trimp, float)

    # Cognitive load: 45 min * 8 effort = 360
    cog_load = calculate_cognitive_load(45.0, 8.0)
    assert cog_load == 360.0


def test_banister_impulse_response_and_ewma():
    loads = np.array([0.0, 150.0, 200.0, 0.0, 250.0, 300.0, 0.0])
    perf = banister_impulse_response(loads, p0=100.0, k1=1.0, tau1=42.0, k2=2.0, tau2=7.0)
    assert len(perf) == len(loads)
    assert perf[0] == 100.0  # Day 0 baseline
    
    # EWMA metrics
    ewma = compute_ewma_metrics(loads.tolist(), ctl_tau=42.0, atl_tau=7.0)
    assert len(ewma["ctl"]) == len(loads)
    assert len(ewma["atl"]) == len(loads)
    assert len(ewma["tsb"]) == len(loads)
    assert len(ewma["acwr"]) == len(loads)
    
    # TSB = CTL - ATL
    for c, a, t in zip(ewma["ctl"], ewma["atl"], ewma["tsb"]):
        assert pytest.approx(c - a, 0.05) == t


def test_banister_optimizer_bounded_fitting():
    # Fallback when data is sparse (N < 5)
    sparse_loads = np.zeros(10)
    sparse_perf = np.full(10, np.nan)
    sparse_perf[3] = 105.0
    sparse_perf[7] = 110.0
    res_sparse = fit_banister_model(sparse_loads, sparse_perf)
    assert res_sparse["status"] == "fallback_population_prior"
    assert res_sparse["params"]["tau1"] == POPULATION_PRIORS["tau1"]

    # Recovery test with sufficient performance observations
    rng = np.random.default_rng(42)
    loads = np.array([200.0 if i % 2 == 0 else 50.0 for i in range(40)])
    true_perf = banister_impulse_response(loads, p0=100.0, k1=1.0, tau1=42.0, k2=2.0, tau2=7.0)
    noisy_perf = np.full(40, np.nan)
    # 8 performance test days
    for d in range(4, 40, 5):
        noisy_perf[d] = true_perf[d] + float(rng.normal(0, 1.0))

    fit_res = fit_banister_model(loads, noisy_perf, n_restarts=3, n_boot=20, seed=42)
    assert fit_res["status"] == "success"
    p = fit_res["params"]
    assert p["tau1"] > p["tau2"]  # Physiological separation constraint
    assert p["k2"] > p["k1"]      # Fatigue scaling constraint


def test_adaptive_workout_prescription_and_safety_overrides():
    # 1. Hard safety override
    rx_rest = prescribe_adaptive_workout(
        fitness_level="intermediate",
        available_duration=40,
        tsb=10.0,
        pain_or_illness=True
    )
    assert rx_rest["action"] == "REST"
    assert rx_rest["duration"] == 15
    assert "SAFETY OVERRIDE" in rx_rest["notes"]
    assert rx_rest["safety_disclaimer"] == SAFETY_DISCLAIMER

    # 2. Deload condition
    rx_deload = prescribe_adaptive_workout(
        fitness_level="advanced",
        available_duration=45,
        tsb=-30.0,
        acwr=1.6
    )
    assert rx_deload["action"] == "DELOAD"
    assert rx_deload["duration"] <= 20
    assert rx_deload["difficulty"] == 1

    # 3. Progressive overload condition
    rx_prog = prescribe_adaptive_workout(
        fitness_level="beginner",
        available_duration=25,
        tsb=5.0,
        acwr=1.0
    )
    assert rx_prog["action"] == "PROGRESS"
    assert rx_prog["duration"] > 25


@pytest.mark.asyncio
async def test_fatigue_api_endpoints():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Register a test user
        reg_res = await client.post("/api/auth/register", json={
            "email": "fatigue_athlete@test.io",
            "password": "Password123!",
            "name": "Athlete"
        })
        token = reg_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. GET state
        state_res = await client.get("/api/v1/research/fatigue/state", headers=headers)
        assert state_res.status_code == 200
        data = state_res.json()
        assert "ctl_fitness" in data
        assert "tsb_readiness" in data
        assert "prescription" in data
        assert "safety_disclaimer" in data

        # 2. POST log training session
        log_res = await client.post("/api/v1/research/fatigue/log", headers=headers, json={
            "session_rpe": 8.0,
            "duration_minutes": 45.0,
            "is_cognitive": False,
            "pain_or_illness": False,
            "notes": "Hard interval session"
        })
        assert log_res.status_code == 200
        log_data = log_res.json()
        assert log_data["atl_fatigue"] > 0.0
