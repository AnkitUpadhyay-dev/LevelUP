"""
Research Event Logging Service.
Provides thin, non-blocking telemetry hooks for quest lifecycle events.
Logs assignment, completion, skip, and expiry with policy metadata & propensities.
"""
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.models import QuestEvent, Quest
import app.research.config as rconfig

logger = logging.getLogger("research.events")


async def log_quest_assignment(
    user_id: int,
    quest: Quest,
    policy_name: str = "rule_engine",
    propensity: float = 1.0,
    experiment_arm: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
    db: Optional[AsyncSession] = None,
) -> Optional[QuestEvent]:
    """Logs the assignment of a quest (from rule engine or contextual bandit)."""
    if not rconfig.RESEARCH_ENABLED or db is None:
        return None

    try:
        user_hash = rconfig.pseudonymize_user_id(user_id)
        now = datetime.now(timezone.utc)
        
        # Infer time slot from scheduled_start if available
        start_hour = int(quest.scheduled_start.split(":")[0]) if quest.scheduled_start else 9
        if start_hour < 12:
            time_slot = "morning"
        elif start_hour < 17:
            time_slot = "afternoon"
        elif start_hour < 21:
            time_slot = "evening"
        else:
            time_slot = "night"

        event = QuestEvent(
            user_id_hash=user_hash,
            quest_id=quest.id,
            quest_type=quest.type or "daily",
            difficulty=quest.difficulty or 1,
            time_slot=time_slot,
            est_minutes=quest.duration_minutes or 30,
            assigned_at=now,
            status="assigned",
            policy_name=policy_name,
            propensity=float(propensity),
            experiment_arm=experiment_arm or rconfig.DEFAULT_EXPERIMENT_ARM,
            context_json=context or {},
            model_version=rconfig.MODEL_VERSIONS.get("bandit", "v1.0"),
            created_at=now,
        )
        db.add(event)
        await db.flush()
        return event
    except Exception as e:
        logger.warning(f"Failed to log quest assignment event (non-fatal): {e}")
        return None


async def log_quest_outcome(
    user_id: int,
    quest_id: int,
    status: str,  # 'completed', 'skipped', 'expired'
    actual_minutes: Optional[int] = None,
    db: Optional[AsyncSession] = None,
) -> Optional[QuestEvent]:
    """Logs the completion or skip transition of a quest."""
    if not rconfig.RESEARCH_ENABLED or db is None:
        return None

    try:
        user_hash = rconfig.pseudonymize_user_id(user_id)
        now = datetime.now(timezone.utc)

        # Find the latest assigned event for this quest
        result = await db.execute(
            select(QuestEvent)
            .where(QuestEvent.quest_id == quest_id, QuestEvent.user_id_hash == user_hash)
            .order_by(QuestEvent.id.desc())
        )
        event = result.scalars().first()

        if event:
            event.status = status
            event.completed_at = now if status == "completed" else None
            event.actual_minutes = actual_minutes or event.est_minutes
        else:
            # Fallback event if assignment wasn't logged earlier
            event = QuestEvent(
                user_id_hash=user_hash,
                quest_id=quest_id,
                status=status,
                completed_at=now if status == "completed" else None,
                actual_minutes=actual_minutes,
                created_at=now,
            )
            db.add(event)

        await db.flush()
        return event
    except Exception as e:
        logger.warning(f"Failed to log quest outcome event (non-fatal): {e}")
        return None
