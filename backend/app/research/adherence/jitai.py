"""
Just-In-Time Adaptive Intervention (JITAI) Engine.

Evaluates real-time adherence risk and prescribes targeted, non-intrusive micro-interventions:
- None (baseline)
- Encouragement Nudge (motivational prompt / streak reminder)
- Lighter Quest (deload difficulty / reduced duration)
- Rest Suggestion (safeguard streak via recovery)

Includes a strict Nudge Fatigue Constraint (e.g., maximum 2 proactive nudges per rolling 7 days)
to prevent habituation and notification burnout.
"""
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import numpy as np


class InterventionType(str, Enum):
    NONE = "NONE"
    ENCOURAGEMENT_NUDGE = "ENCOURAGEMENT_NUDGE"
    LIGHTER_QUEST = "LIGHTER_QUEST"
    REST_SUGGESTION = "REST_SUGGESTION"


@dataclass
class JITAIDecision:
    risk_score: float
    risk_level: str  # low, moderate, high, severe
    suggested_intervention: InterventionType
    rationale: str
    action_modified: bool
    nudge_suppressed_by_budget: bool = False


@dataclass
class NudgeTracker:
    """Tracks timestamps/days of recent active nudges per user."""
    max_nudges_per_week: int = 2
    nudge_history_days: List[int] = field(default_factory=list)

    def can_send_nudge(self, current_day: int) -> bool:
        # Prune nudges older than 7 days
        self.nudge_history_days = [d for d in self.nudge_history_days if (current_day - d) < 7]
        return len(self.nudge_history_days) < self.max_nudges_per_week

    def record_nudge(self, current_day: int) -> None:
        self.nudge_history_days.append(current_day)


class JITAIEngine:
    """
    Decides adaptive intervention based on predicted risk, current streak,
    physical readiness (TSB), and historical nudge fatigue constraints.
    """

    def __init__(
        self,
        moderate_risk_threshold: float = 0.35,
        high_risk_threshold: float = 0.60,
        severe_risk_threshold: float = 0.80,
        max_nudges_per_week: int = 2,
    ):
        self.mod_thresh = moderate_risk_threshold
        self.high_thresh = high_risk_threshold
        self.sev_thresh = severe_risk_threshold
        self.max_nudges = max_nudges_per_week
        self.user_trackers: Dict[str, NudgeTracker] = {}

    def get_tracker(self, user_id: str) -> NudgeTracker:
        if user_id not in self.user_trackers:
            self.user_trackers[user_id] = NudgeTracker(max_nudges_per_week=self.max_nudges)
        return self.user_trackers[user_id]

    def evaluate_intervention(
        self,
        user_id: str,
        current_day: int,
        predicted_miss_risk: float,
        current_streak: int,
        readiness_tsb: float = 0.0,
        has_pain_flag: bool = False,
    ) -> JITAIDecision:
        """
        Determines the optimal adaptive action for day t+1.
        """
        tracker = self.get_tracker(user_id)

        # 1. Hard safety override: pain or extreme physiological fatigue -> REST
        if has_pain_flag or readiness_tsb < -30.0:
            return JITAIDecision(
                risk_score=predicted_miss_risk,
                risk_level="severe",
                suggested_intervention=InterventionType.REST_SUGGESTION,
                rationale="Safety override: High fatigue/pain detected. Rest day prescribed to safeguard health and streak.",
                action_modified=True,
            )

        # 2. Severe risk of drop/miss (> 0.80) -> Rest or light deload
        if predicted_miss_risk >= self.sev_thresh:
            return JITAIDecision(
                risk_score=predicted_miss_risk,
                risk_level="severe",
                suggested_intervention=InterventionType.REST_SUGGESTION,
                rationale="Severe relapse probability detected. Rest quest assigned to protect habit momentum.",
                action_modified=True,
            )

        # 3. High risk (0.60 <= risk < 0.80) -> Deload quest (lower difficulty)
        if predicted_miss_risk >= self.high_thresh:
            return JITAIDecision(
                risk_score=predicted_miss_risk,
                risk_level="high",
                suggested_intervention=InterventionType.LIGHTER_QUEST,
                rationale="High miss risk: Automatically reducing quest difficulty and duration by 50% for an easy win.",
                action_modified=True,
            )

        # 4. Moderate risk (0.35 <= risk < 0.60) -> Encouragement Nudge (subject to budget)
        if predicted_miss_risk >= self.mod_thresh:
            if tracker.can_send_nudge(current_day):
                tracker.record_nudge(current_day)
                return JITAIDecision(
                    risk_score=predicted_miss_risk,
                    risk_level="moderate",
                    suggested_intervention=InterventionType.ENCOURAGEMENT_NUDGE,
                    rationale=f"You're on a {current_streak}-day streak! A quick 10-minute session will keep your momentum alive.",
                    action_modified=False,
                    nudge_suppressed_by_budget=False,
                )
            else:
                # Nudge budget exhausted! Fallback silently to lighter quest to avoid notification fatigue
                return JITAIDecision(
                    risk_score=predicted_miss_risk,
                    risk_level="moderate",
                    suggested_intervention=InterventionType.LIGHTER_QUEST,
                    rationale="Weekly nudge budget reached; silently easing quest load to protect momentum without notification spam.",
                    action_modified=True,
                    nudge_suppressed_by_budget=True,
                )

        # 5. Low risk (< 0.35) -> Normal flow
        return JITAIDecision(
            risk_score=predicted_miss_risk,
            risk_level="low",
            suggested_intervention=InterventionType.NONE,
            rationale="Adherence risk is low. Maintain current standard progression.",
            action_modified=False,
        )
