import pytest
import numpy as np
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import engine, Base
from app.research.bandit.arms import ARMS, N_ARMS, get_arm
from app.research.bandit.context import build_context_vector, CONTEXT_DIM
from app.research.bandit.guardrails import apply_guardrails
from app.research.bandit.reward import compute_reward
from app.research.bandit.algorithms import (
    LinUCBPolicy,
    LinTSPolicy,
    UCB1Policy,
    EpsilonGreedyPolicy,
    RuleEngineBaseline,
)
from app.research.bandit.mabwiser_adapter import MABWiserLinUCBAdapter, HAS_MABWISER
from app.research.bandit.ope import OffPolicyEvaluator


def test_arms_and_context_vector():
    assert N_ARMS == 9
    assert len(ARMS) == 9
    arm_0 = get_arm(0)
    assert arm_0.difficulty_name == "easy"
    assert arm_0.time_slot == "morning"

    ctx = build_context_vector(
        hour=14,
        day_of_week=2,
        current_streak=5,
        completion_rate_7d=0.8,
        yesterday_outcome=1,
        assigned_today=2,
        user_level=10,
        readiness_tsb=-12.5,
    )
    assert len(ctx) == CONTEXT_DIM
    assert ctx[0] == 1.0  # Bias term
    assert 0.0 <= ctx[5] <= 1.0  # Streak norm
    assert 0.0 <= ctx[13] <= 1.0  # TSB norm


def test_guardrail_masking():
    # 1. Pain or illness masks medium and hard arms
    avail_pain, mask_pain = apply_guardrails(pain_or_illness=True)
    for aid in avail_pain:
        assert get_arm(aid).difficulty_level == 1
    assert len(mask_pain) >= 1

    # 2. Acute fatigue (TSB < -25) masks hard arms
    avail_fatigue, mask_fatigue = apply_guardrails(readiness_tsb=-30.0)
    for aid in avail_fatigue:
        assert get_arm(aid).difficulty_level < 3
    assert len(mask_fatigue) == 1

    # 3. Repeated skips (2 skips) masks hard arms
    avail_skips, mask_skips = apply_guardrails(consecutive_skips=2)
    for aid in avail_skips:
        assert get_arm(aid).difficulty_level < 3


def test_reward_formulations():
    # Binary
    assert compute_reward(completed=True, difficulty=2, shaped=False) == 1.0
    assert compute_reward(completed=False, difficulty=2, shaped=False) == 0.0

    # Shaped
    assert compute_reward(completed=True, difficulty=3, shaped=True) == 2.2
    assert compute_reward(completed=False, difficulty=1, shaped=True, is_overloaded=True) < -0.5


def test_linucb_and_lints_policies():
    ctx = np.ones(CONTEXT_DIM)
    linucb = LinUCBPolicy(dim=CONTEXT_DIM, alpha=1.0, seed=42)
    lints = LinTSPolicy(dim=CONTEXT_DIM, v=0.5, seed=42)

    # LinUCB select & update
    arm_u, prop_u = linucb.select(ctx)
    assert 0 <= arm_u < N_ARMS
    assert 0.0 < prop_u <= 1.0
    linucb.update(ctx, arm_u, 1.0)

    # LinTS select & update
    arm_t, prop_t = lints.select(ctx)
    assert 0 <= arm_t < N_ARMS
    assert 0.0 < prop_t <= 1.0
    lints.update(ctx, arm_t, 1.0)


@pytest.mark.skipif(not HAS_MABWISER, reason="MABWiser library not available")
def test_mabwiser_cross_validation_adapter():
    ctx = np.ones(CONTEXT_DIM)
    mab_adapter = MABWiserLinUCBAdapter(n_arms=N_ARMS, alpha=1.0, seed=42)
    arm, prop = mab_adapter.select(ctx)
    assert 0 <= arm < N_ARMS
    mab_adapter.update(ctx, arm, 1.0)
    # After update, should predict expectations
    arm2, prop2 = mab_adapter.select(ctx)
    assert 0 <= arm2 < N_ARMS


def test_off_policy_evaluator():
    evaluator = OffPolicyEvaluator(n_arms=N_ARMS)
    N = 50
    rng = np.random.default_rng(42)

    contexts = rng.normal(0, 1, size=(N, CONTEXT_DIM))
    actions = rng.integers(0, N_ARMS, size=N)
    rewards = rng.binomial(1, 0.7, size=N).astype(float)
    propensities = np.full(N, 1.0 / N_ARMS)

    eval_probs = np.full((N, N_ARMS), 1.0 / N_ARMS)

    ope = evaluator.evaluate(
        contexts=contexts,
        actions=actions,
        rewards=rewards,
        propensities=propensities,
        eval_action_probs=eval_probs,
    )

    assert 0.0 <= ope["ipw"] <= 1.5
    assert 0.0 <= ope["snipw"] <= 1.0
    assert 0.0 <= ope["dm"] <= 1.0
    assert 0.0 <= ope["dr"] <= 1.5


@pytest.mark.asyncio
async def test_bandit_api_endpoints():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Register test user
        reg_res = await client.post("/api/auth/register", json={
            "email": "bandit_hunter@test.io",
            "password": "Password123!",
            "name": "BanditHunter"
        })
        token = reg_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. POST select
        sel_res = await client.post("/api/v1/research/bandit/select", headers=headers, json={
            "target_hour": 10,
            "target_dow": 1,
            "readiness_tsb": 5.0,
            "pain_or_illness": False,
            "consecutive_skips": 0,
        })
        assert sel_res.status_code == 200
        sel_data = sel_res.json()
        assert "selected_arm_id" in sel_data
        assert "difficulty_tier" in sel_data
        assert "propensity" in sel_data
        arm_id = sel_data["selected_arm_id"]

        # 2. POST feedback
        fb_res = await client.post("/api/v1/research/bandit/feedback", headers=headers, json={
            "quest_id": 1,
            "arm_id": arm_id,
            "completed": True,
            "context": [1.0] * CONTEXT_DIM,
            "shaped_reward": False,
        })
        assert fb_res.status_code == 200
        fb_data = fb_res.json()
        assert fb_data["status"] == "policy_updated"
        assert fb_data["reward_scalar"] == 1.0
