"""
Synthetic User Simulation Engine for Gamified Task Progression.
Simulates quest assignments, completions, skips, habit evolution, and streaks
using grounded behavioral equations and seeded random processes.
"""
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Callable, Tuple
import numpy as np
from app.research.simulation.persona import UserPersona


def sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-np.clip(x, -15.0, 15.0))))


@dataclass
class QuestItem:
    quest_id: int
    quest_type: str
    difficulty: int  # 1 to 5
    time_slot: str  # 'morning', 'afternoon', 'evening', 'night'
    est_minutes: int
    category: str = "Knowledge"


@dataclass
class SimulationStepResult:
    day: int
    quest: QuestItem
    assigned_action: str
    propensity: float
    completed: bool
    completion_prob: float
    habit_strength: float
    current_streak: int
    fatigue_level: float
    reward: float


class UserSimulator:
    """
    Simulates a synthetic agent interacting with assigned quests across T days.
    Every stochastic element is drawn from an explicit numpy.random.Generator.
    """

    def __init__(
        self,
        persona: UserPersona,
        seed: int = 42,
        fatigue_provider: Optional[Callable[[int, int], float]] = None,
    ):
        self.persona = persona
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.fatigue_provider = fatigue_provider

        # State variables
        self.current_day: int = 0
        self.habit_strength: float = 0.1
        self.current_streak: int = 0
        self.total_completed: int = 0
        self.history: List[SimulationStepResult] = []

    def compute_slot_fit(self, quest_slot: str) -> float:
        """Returns 1.0 if perfectly aligned with preferred slot, down to -1.0 for opposite slot."""
        order = ["morning", "afternoon", "evening", "night"]
        if quest_slot not in order or self.persona.preferred_slot not in order:
            return 0.0
        dist = abs(order.index(quest_slot) - order.index(self.persona.preferred_slot))
        # distance 0 -> 1.0, distance 1 -> 0.2, distance 2 -> -0.4, distance 3 -> -1.0
        return 1.0 - (dist * 0.65)

    def compute_completion_probability(
        self,
        quest: QuestItem,
        fatigue: float = 0.0,
    ) -> float:
        """
        Computes P(complete) as a logistic function of:
        - Baseline motivation
        - Perceived difficulty penalty
        - Physical/cognitive fatigue penalty (hook for Phase 1 Banister model)
        - Streak preservation incentive (loss aversion)
        - Circadian time-slot fit
        - Autoregressive habit strength
        - Stochastic Gaussian noise
        """
        p = self.persona

        # Normalized difficulty in [0.2, 1.0]
        norm_diff = quest.difficulty / 5.0

        # Time slot fit [-1.0, 1.0]
        slot_fit = self.compute_slot_fit(quest.time_slot)

        # Streak incentive: diminishing returns log(1 + streak)
        streak_term = np.log1p(min(self.current_streak, 30)) / np.log1p(30)

        # Latent log-odds z
        z = (
            (p.baseline_motivation - 0.5) * 3.5
            - p.difficulty_sensitivity * (norm_diff * 4.0 - 1.5)
            - p.fatigue_sensitivity * (fatigue * 3.0)
            + p.streak_sensitivity * (streak_term * 2.0)
            + p.slot_sensitivity * (slot_fit * 1.5)
            + self.habit_strength * 2.5
        )

        prob = sigmoid(z)
        # Bounded between 0.02 and 0.98 to avoid trivial certainty
        return float(np.clip(prob, 0.02, 0.98))

    def step(
        self,
        quest: QuestItem,
        assigned_action: str = "default",
        propensity: float = 1.0,
        override_fatigue: Optional[float] = None,
    ) -> SimulationStepResult:
        """Executes a single quest evaluation step."""
        # Determine fatigue: external provider hook or default baseline
        if override_fatigue is not None:
            fatigue = override_fatigue
        elif self.fatigue_provider is not None:
            fatigue = self.fatigue_provider(self.current_day, quest.difficulty)
        else:
            # Baseline proxy: fatigue rises with difficulty, decays overnight
            fatigue = float(np.clip(quest.difficulty * 0.12, 0.0, 1.0))

        prob = self.compute_completion_probability(quest, fatigue=fatigue)

        # Draw binary outcome with seeded Generator
        roll = self.rng.random()
        completed = bool(roll < prob)

        # Update habit strength: AR(1) EWMA: h_t = 0.85 * h_{t-1} + 0.15 * outcome
        alpha = 0.85
        self.habit_strength = alpha * self.habit_strength + (1.0 - alpha) * (1.0 if completed else 0.0)

        # Update streak
        if completed:
            self.current_streak += 1
            self.total_completed += 1
            reward = 1.0
        else:
            self.current_streak = 0
            reward = 0.0

        result = SimulationStepResult(
            day=self.current_day,
            quest=quest,
            assigned_action=assigned_action,
            propensity=propensity,
            completed=completed,
            completion_prob=prob,
            habit_strength=self.habit_strength,
            current_streak=self.current_streak,
            fatigue_level=fatigue,
            reward=reward,
        )
        self.history.append(result)
        self.current_day += 1
        return result

    def run_simulation(
        self,
        days: int = 30,
        quest_generator: Optional[Callable[[int], QuestItem]] = None,
    ) -> List[SimulationStepResult]:
        """Runs multi-day sequential simulation."""
        results = []
        for day in range(days):
            if quest_generator:
                quest = quest_generator(day)
            else:
                # Default synthetic daily quest
                difficulty = int(self.rng.integers(1, 4))
                slot = self.persona.preferred_slot
                quest = QuestItem(
                    quest_id=day + 1,
                    quest_type="daily",
                    difficulty=difficulty,
                    time_slot=slot,
                    est_minutes=30,
                )
            res = self.step(quest)
            results.append(res)
        return results
