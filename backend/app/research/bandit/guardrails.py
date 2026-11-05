"""
Safety Guardrails & Action Masking for Contextual Bandit Assignment.
Prevents assigning overwhelming or unsafe tasks by filtering candidate arms.
Every masking event is logged for safety auditability and regret analysis.
"""
import logging
from typing import List, Dict, Any, Tuple
from app.research.bandit.arms import ARMS, BanditArm, N_ARMS

logger = logging.getLogger("research.bandit.guardrails")


def apply_guardrails(
    readiness_tsb: float = 0.0,
    consecutive_skips: int = 0,
    pain_or_illness: bool = False,
    is_gym_goer: bool = False,
) -> Tuple[List[int], List[Dict[str, Any]]]:
    """
    Applies hard constraints to mask unsafe or maladaptive arms.
    Returns:
        available_arms: list of permitted arm IDs
        masking_events: audit log of which arms were masked and why
    """
    available = [arm.arm_id for arm in ARMS]
    masking_events = []

    # 1. Hard Safety Override: Pain or Illness -> Only Easy arms allowed
    if pain_or_illness:
        masked = [a.arm_id for a in ARMS if a.difficulty_level > 1]
        available = [aid for aid in available if aid not in masked]
        masking_events.append({
            "trigger": "pain_or_illness",
            "masked_arms": masked,
            "reason": "Hard health safety override; restrict to gentle difficulty.",
        })

    # 2. High Acute Fatigue: TSB < -25.0 -> Mask Hard arms (difficulty 3)
    elif readiness_tsb < -25.0:
        masked = [a.arm_id for a in ARMS if a.difficulty_level == 3]
        available = [aid for aid in available if aid not in masked]
        masking_events.append({
            "trigger": "low_tsb_fatigue",
            "tsb_value": round(readiness_tsb, 2),
            "masked_arms": masked,
            "reason": "Acute physiological fatigue; prohibit hard difficulty tier.",
        })

    # 3. Repeated Skips / Frustration Buffer: 2+ consecutive skips -> Mask Hard arms
    if consecutive_skips >= 2:
        masked = [a.arm_id for a in ARMS if a.difficulty_level == 3 and a.arm_id in available]
        if masked:
            available = [aid for aid in available if aid not in masked]
            masking_events.append({
                "trigger": "consecutive_skips_buffer",
                "skips_count": consecutive_skips,
                "masked_arms": masked,
                "reason": "Demotivation recovery; buffer user with easy/medium quests.",
            })

    # Fallback safety: ensure at least 1 arm remains
    if not available:
        available = [0]  # Arm 0: Easy Morning

    if masking_events:
        logger.info(f"Guardrails engaged: {len(masking_events)} rules triggered, {len(available)}/{N_ARMS} arms open.")

    return available, masking_events
