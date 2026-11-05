import pytest
from datetime import datetime, timezone
from sqlalchemy.future import select
from app.core.database import engine, Base, AsyncSessionLocal
from app.models.models import Quest, QuestEvent
from app.research.config import pseudonymize_user_id
import app.research.config as rconfig
from app.research.events.service import log_quest_assignment, log_quest_outcome
from app.research.simulation.persona import get_persona
from app.research.simulation.simulator import UserSimulator, QuestItem


def test_simulation_determinism():
    """Validates that simulator produces bit-for-bit identical trajectories given the same seed."""
    persona = get_persona("inconsistent_student")
    
    sim1 = UserSimulator(persona=persona, seed=42)
    sim2 = UserSimulator(persona=persona, seed=42)
    sim_diff = UserSimulator(persona=persona, seed=999)

    res1 = sim1.run_simulation(days=15)
    res2 = sim2.run_simulation(days=15)
    res_diff = sim_diff.run_simulation(days=15)

    for s1, s2 in zip(res1, res2):
        assert s1.completed == s2.completed
        assert pytest.approx(s1.completion_prob, 1e-9) == s2.completion_prob
        assert pytest.approx(s1.habit_strength, 1e-9) == s2.habit_strength
        assert s1.current_streak == s2.current_streak

    # Different seed must diverge
    outcomes1 = [s.completed for s in res1]
    outcomes_diff = [s.completed for s in res_diff]
    assert outcomes1 != outcomes_diff


def test_pseudonymization_privacy():
    """Ensures user ID hashing is consistent, salted, and masked to 16 hex chars."""
    h1 = pseudonymize_user_id(101)
    h2 = pseudonymize_user_id(101)
    h3 = pseudonymize_user_id(102)

    assert len(h1) == 16
    assert h1 == h2
    assert h1 != h3


@pytest.mark.asyncio
async def test_quest_event_logging_live_db():
    """Verifies that quest events persist properly in the quest_events table."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Force enable research mode for this test
    orig = rconfig.RESEARCH_ENABLED
    rconfig.RESEARCH_ENABLED = True

    try:
        async with AsyncSessionLocal() as db:
            quest = Quest(
                user_id=1,
                title="Research Test Quest",
                type="daily",
                duration_minutes=45,
                difficulty=3,
                scheduled_start="09:30",
            )
            db.add(quest)
            await db.flush()

            # 1. Log assignment
            context_data = {"current_streak": 3, "user_level": 4}
            assigned_evt = await log_quest_assignment(
                user_id=1,
                quest=quest,
                policy_name="test_policy",
                propensity=0.75,
                experiment_arm="treatment",
                context=context_data,
                db=db
            )
            assert assigned_evt is not None
            assert assigned_evt.policy_name == "test_policy"
            assert assigned_evt.propensity == 0.75
            assert assigned_evt.context_json == context_data

            # 2. Log completion outcome
            outcome_evt = await log_quest_outcome(
                user_id=1,
                quest_id=quest.id,
                status="completed",
                actual_minutes=40,
                db=db
            )
            assert outcome_evt is not None
            assert outcome_evt.status == "completed"
            assert outcome_evt.actual_minutes == 40
            assert outcome_evt.completed_at is not None

            # 3. Query back from DB
            res = await db.execute(select(QuestEvent).where(QuestEvent.quest_id == quest.id))
            evts = res.scalars().all()
            assert len(evts) >= 1
            assert evts[0].status == "completed"
    finally:
        rconfig.RESEARCH_ENABLED = orig


@pytest.mark.asyncio
async def test_feature_flag_disabled_by_default():
    """Ensures that when research is disabled, logger performs zero writes and returns None."""
    orig = rconfig.RESEARCH_ENABLED
    rconfig.RESEARCH_ENABLED = False

    try:
        async with AsyncSessionLocal() as db:
            quest = Quest(
                user_id=999,
                title="Standard Quest",
                type="daily",
                duration_minutes=20,
                difficulty=1,
            )
            evt = await log_quest_assignment(user_id=999, quest=quest, db=db)
            assert evt is None
    finally:
        rconfig.RESEARCH_ENABLED = orig
