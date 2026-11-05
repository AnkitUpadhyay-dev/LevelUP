"""
Unit and Integration Tests for Phase 3 Adherence, Relapse Prediction & JITAI.

Includes:
1. Strict No-Leakage Verification (mutating future data does not alter day t features)
2. Predictive Models & Bootstrap CIs
3. Survival Analysis (Kaplan-Meier and Cox PH)
4. JITAI Decision Engine with Nudge Fatigue Constraint
5. FastAPI Endpoint Contract Testing
"""
import copy
import pytest
import numpy as np
import pandas as pd
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.research.adherence.features import (
    DailyUserRecord,
    extract_adherence_features,
    build_realtime_feature_vector,
    FEATURE_COLUMNS,
)
from app.research.adherence.models import (
    NaiveTodayBaseline,
    Rolling7dBaseline,
    CalibratedLogisticModel,
    GradientBoostingAdherenceModel,
    StreakSurvivalAnalyzer,
    evaluate_adherence_model,
)
from app.research.adherence.jitai import JITAIEngine, InterventionType
import app.research.config as rconfig


def test_strict_temporal_no_leakage():
    """
    Formal unit test proving absence of data leakage.
    Mutates future outcomes (Day t+1, t+2, ...) and verifies that
    features generated as of Day t remain bitwise identical.
    """
    records = []
    # Build 14-day history
    for d in range(14):
        records.append(
            DailyUserRecord(
                user_id="user_leakage_test",
                day=d,
                day_of_week=d % 7,
                quests_assigned=2,
                quests_completed=1 if d % 2 == 0 else 2,
                quests_skipped=0,
                est_minutes=45.0,
                actual_minutes=40.0,
                xp_earned=50.0,
                tsb=5.0,
                easy_count=1,
                med_count=1,
                hard_count=0,
            )
        )

    # Extract baseline features
    df_original = extract_adherence_features(records, min_history_days=7)
    target_row_orig = df_original[df_original["as_of_day"] == 8].iloc[0]

    # Mutate FUTURE records (day >= 9) drastically
    mutated_records = copy.deepcopy(records)
    for r in mutated_records:
        if r.day >= 9:
            r.quests_completed = 0  # complete failure in future
            r.quests_skipped = 10
            r.actual_minutes = 999.0
            r.xp_earned = 0.0
            r.tsb = -50.0
            r.hard_count = 5

    df_mutated = extract_adherence_features(mutated_records, min_history_days=7)
    target_row_mutated = df_mutated[df_mutated["as_of_day"] == 8].iloc[0]

    # Assert that every single feature column for Day 8 is strictly identical
    for col in FEATURE_COLUMNS:
        orig_val = target_row_orig[col]
        mut_val = target_row_mutated[col]
        assert np.isclose(orig_val, mut_val, atol=1e-6), (
            f"LEAKAGE DETECTED in feature '{col}': Day 8 value changed from {orig_val} to {mut_val} after mutating future days!"
        )


def test_adherence_models_and_bootstrap_ci():
    """Verifies that all adherence models fit, predict valid probabilities, and calculate CIs."""
    rng = np.random.default_rng(42)
    n = 150
    p = len(FEATURE_COLUMNS)
    X = rng.normal(0, 1, size=(n, p))
    # Synthetic target with signal
    z = X[:, 0] * 1.5 - X[:, 7] * 1.2 + rng.normal(0, 0.5, size=n)
    y = (z > 0).astype(int)

    # Train/test split
    X_train, X_test = X[:100], X[100:]
    y_train, y_test = y[:100], y[100:]

    models = [
        ("NaiveToday", NaiveTodayBaseline().fit(X_train, y_train)),
        ("Rolling7d", Rolling7dBaseline().fit(X_train, y_train)),
        ("CalibratedLogistic", CalibratedLogisticModel().fit(X_train, y_train)),
        ("HistGradientBoosting", GradientBoostingAdherenceModel(max_iter=30).fit(X_train, y_train)),
    ]

    for name, model in models:
        probs = model.predict_proba(X_test)
        assert probs.shape == (50, 2)
        assert np.all(probs >= 0.0) and np.all(probs <= 1.0)
        assert np.allclose(probs.sum(axis=1), 1.0)

        # Verify bootstrap metrics summary
        summary = evaluate_adherence_model(model, X_test, y_test, model_name=name, n_bootstrap=50)
        for m_key in ["pr_auc", "roc_auc", "brier_score"]:
            item = summary[m_key]
            assert item.ci_lower <= item.estimate <= item.ci_upper or np.isclose(item.ci_lower, item.estimate)


def test_survival_analysis():
    """Verifies Kaplan-Meier and Cox PH fitting."""
    rng = np.random.default_rng(42)
    n = 40
    durations = rng.integers(1, 30, size=n)
    events = rng.choice([0, 1], size=n, p=[0.3, 0.7])
    df = pd.DataFrame({
        "streak_duration": durations,
        "broken": events,
        "tsb": rng.normal(0, 10, size=n),
        "hard_frac": rng.uniform(0, 1, size=n),
    })

    analyzer = StreakSurvivalAnalyzer()
    kmf = analyzer.fit_kaplan_meier(df["streak_duration"].values, df["broken"].values)
    assert kmf.survival_function_ is not None

    cph = analyzer.fit_cox_ph(df, duration_col="streak_duration", event_col="broken")
    assert "tsb" in cph.params_
    assert "hard_frac" in cph.params_


def test_jitai_nudge_fatigue_budget():
    """
    Verifies that the JITAI engine enforces weekly nudge caps,
    preventing notification spam and falling back to silent deloads.
    """
    engine = JITAIEngine(
        moderate_risk_threshold=0.35,
        high_risk_threshold=0.60,
        severe_risk_threshold=0.80,
        max_nudges_per_week=2,
    )
    user_id = "test_fatigued_user"

    # Day 1: Moderate risk -> Nudge #1 granted
    d1 = engine.evaluate_intervention(user_id, current_day=1, predicted_miss_risk=0.45, current_streak=5)
    assert d1.suggested_intervention == InterventionType.ENCOURAGEMENT_NUDGE
    assert not d1.nudge_suppressed_by_budget

    # Day 2: Moderate risk -> Nudge #2 granted
    d2 = engine.evaluate_intervention(user_id, current_day=2, predicted_miss_risk=0.50, current_streak=6)
    assert d2.suggested_intervention == InterventionType.ENCOURAGEMENT_NUDGE
    assert not d2.nudge_suppressed_by_budget

    # Day 4: Moderate risk -> Nudge budget EXCEEDED (2 in past 7 days)
    # Must suppress nudge and fall back to silent LIGHTER_QUEST
    d4 = engine.evaluate_intervention(user_id, current_day=4, predicted_miss_risk=0.52, current_streak=7)
    assert d4.suggested_intervention == InterventionType.LIGHTER_QUEST
    assert d4.nudge_suppressed_by_budget is True

    # Day 9: Day 1 nudge has now aged out (> 7 days). Budget available again!
    d9 = engine.evaluate_intervention(user_id, current_day=9, predicted_miss_risk=0.48, current_streak=10)
    assert d9.suggested_intervention == InterventionType.ENCOURAGEMENT_NUDGE
    assert not d9.nudge_suppressed_by_budget


def test_jitai_safety_overrides():
    """Verifies that severe risk, physical pain or extreme fatigue override nudges to rest."""
    engine = JITAIEngine()
    user_id = "safety_user"

    # Pain flag -> REST
    d_pain = engine.evaluate_intervention(user_id, current_day=1, predicted_miss_risk=0.20, current_streak=3, has_pain_flag=True)
    assert d_pain.suggested_intervention == InterventionType.REST_SUGGESTION

    # Extreme negative TSB -> REST
    d_fatigue = engine.evaluate_intervention(user_id, current_day=1, predicted_miss_risk=0.30, current_streak=3, readiness_tsb=-35.0)
    assert d_fatigue.suggested_intervention == InterventionType.REST_SUGGESTION

    # High risk -> LIGHTER_QUEST
    d_high = engine.evaluate_intervention(user_id, current_day=1, predicted_miss_risk=0.70, current_streak=3)
    assert d_high.suggested_intervention == InterventionType.LIGHTER_QUEST


@pytest.mark.asyncio
async def test_adherence_risk_api_endpoint():
    """Tests GET /api/v1/research/adherence/risk endpoint contract."""
    from app.core.database import engine, Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    orig_flag = rconfig.RESEARCH_ENABLED
    rconfig.RESEARCH_ENABLED = True
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Register / login
            reg_res = await client.post("/api/auth/register", json={
                "email": "adherence_user@test.io",
                "password": "Password123!",
                "name": "Adherence Tester"
            })
            token = reg_res.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Query risk
            res = await client.get("/api/v1/research/adherence/risk", headers=headers)
            assert res.status_code == 200
            data = res.json()
            assert "risk_score" in data
            assert "risk_level" in data
            assert "suggested_intervention" in data
            assert "top_factors" in data
            assert isinstance(data["top_factors"], list)
            assert 0.0 <= data["risk_score"] <= 1.0
    finally:
        rconfig.RESEARCH_ENABLED = orig_flag
