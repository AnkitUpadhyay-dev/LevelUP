"""
Agent-Based Model (ABM) for Progression Dynamics and User Retention.

Built with Mesa 3.3.1.
Simulates longitudinal player cohorts under Self-Determination Theory (SDT),
Fogg Behavior Model (B = M * A * P), Goal-Gradient Surges, and Grind-Fatigue Penalties.
"""
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
import mesa

from app.research.gamification.curves import GLOBAL_CURVES, NormalizedCurveFamily


@dataclass
class AgentConfig:
    base_motivation: float = 0.60
    base_ability: float = 0.70
    goal_gradient_gamma: float = 0.65  # Surge intensity when near level-up
    grind_fatigue_eta: float = 0.04    # Grind fatigue accumulation rate
    patience_threshold_tau: int = 6    # Days allowed before grind fatigue sets in
    attrition_threshold: float = 0.18  # Motivation floor below which churn occurs
    streak_sensitivity: float = 0.15   # Loss aversion boost from active streaks


class GamificationAgent(mesa.Agent):
    """
    Simulated human agent progressing through a gamified level system.
    """

    def __init__(
        self,
        model: "GamificationModel",
        unique_id: int,
        curve_name: str,
        config: Optional[AgentConfig] = None,
        seed: int = 42,
    ):
        super().__init__(model)
        self.unique_id = unique_id
        self.curve_name = curve_name
        self.config = config or AgentConfig()
        self.random_gen = np.random.default_rng(seed + unique_id * 31)

        # Progression State
        self.total_xp: float = 0.0
        self.level: int = 1
        self.days_in_level: int = 0
        self.current_streak: int = 0
        self.total_quests_completed: int = 0
        self.days_active: int = 0
        self.is_active: bool = True
        self.churn_day: Optional[int] = None

        # Psychological Latent State (SDT & Fogg)
        self.competence: float = 0.65
        self.autonomy: float = 0.70
        self.grind_fatigue: float = 0.0
        self.effective_motivation: float = self.config.base_motivation

    def step(self) -> None:
        if not self.is_active:
            return

        self.days_active += 1
        self.days_in_level += 1

        # 1. Progression check from curves engine
        prev_level = self.level
        current_level, xp_in_lvl, req_xp, progress_frac = self.model.curves.get_level_state(
            self.curve_name, self.total_xp
        )
        if current_level > prev_level:
            levels_gained = current_level - prev_level
            self.level = current_level
            self.days_in_level = 0
            self.grind_fatigue = max(0.0, self.grind_fatigue - 0.60 * levels_gained)
            self.competence = min(1.0, self.competence + 0.15 * levels_gained)
        else:
            self.level = current_level

        # 2. Goal-Gradient Effect: Motivation surges as agent nears level-up
        # Nonlinear convex surge: gamma * (progress_frac ^ 2)
        goal_surge = self.config.goal_gradient_gamma * (progress_frac ** 2)

        # 3. Streak Loss Aversion
        streak_boost = min(0.30, np.log1p(self.current_streak) * self.config.streak_sensitivity)

        # 4. Grind-Fatigue Dynamics:
        # If agent is stuck at the same level past their patience threshold, fatigue builds up
        excess_days = max(0, self.days_in_level - self.config.patience_threshold_tau)
        if excess_days > 0:
            self.grind_fatigue += self.config.grind_fatigue_eta * (excess_days / 3.0)
            # Competence degrades under prolonged drought
            self.competence = max(0.10, self.competence - 0.015 * excess_days)
        else:
            # Mild recovery when progressing normally
            self.grind_fatigue = max(0.0, self.grind_fatigue - 0.05)

        # 5. Effective Motivation Calculation (Fogg B = M * A * P)
        raw_motivation = (
            self.config.base_motivation
            + goal_surge
            + streak_boost
            + 0.15 * (self.competence - 0.5)
            - 0.35 * self.grind_fatigue
        )
        self.effective_motivation = float(np.clip(raw_motivation, 0.02, 0.98))

        # 6. Quest Action Resolution
        # Daily quest difficulty drawn around level
        daily_difficulty = float(np.clip(1.5 + (self.level / 15.0), 1.0, 4.0))
        # Probability of quest completion
        ability_match = self.config.base_ability - (daily_difficulty / 5.0)
        logit = (self.effective_motivation - 0.5) * 3.5 + ability_match * 2.0
        prob_complete = float(1.0 / (1.0 + np.exp(-np.clip(logit, -10.0, 10.0))))

        # Draw completion outcome
        completed = bool(self.random_gen.random() < prob_complete)

        if completed:
            self.total_quests_completed += 1
            self.current_streak += 1
            # Base daily XP + streak bonus (matches LevelUP formula: 100 * (1 + 0.2*diff) * streak_bonus)
            streak_multiplier = 1.0 + min(self.current_streak * 0.05, 0.50)
            earned_xp = 120.0 * (1.0 + daily_difficulty * 0.2) * streak_multiplier
            self.total_xp += earned_xp

            # Competence micro-boost
            self.competence = min(1.0, self.competence + 0.01)

            # Check if Level-Up occurred!
            new_level, _, _, _ = self.model.curves.get_level_state(self.curve_name, self.total_xp)
            if new_level > self.level:
                # LEVEL UP EVENT!
                levels_gained = new_level - self.level
                self.level = new_level
                self.days_in_level = 0
                # Relieve grind fatigue and boost competence significantly
                self.grind_fatigue = max(0.0, self.grind_fatigue - 0.60 * levels_gained)
                self.competence = min(1.0, self.competence + 0.15 * levels_gained)
        else:
            self.current_streak = 0

        # 7. Churn / Attrition Evaluation
        # If effective motivation collapses below threshold and no streak protects them
        if (
            self.effective_motivation < self.config.attrition_threshold
            and self.current_streak == 0
            and self.days_in_level > self.config.patience_threshold_tau
        ):
            # Roll hazard of dropping out
            dropout_prob = float(np.clip(0.15 + (self.grind_fatigue * 0.25), 0.05, 0.60))
            if self.random_gen.random() < dropout_prob:
                self.is_active = False
                self.churn_day = self.model.current_day


class GamificationModel(mesa.Model):
    """
    Simulation environment running cohort simulations across progression curves.
    """

    def __init__(
        self,
        curve_name: str = "polynomial",
        n_agents: int = 100,
        days: int = 90,
        config: Optional[AgentConfig] = None,
        seed: int = 42,
    ):
        super().__init__()
        self.curve_name = curve_name
        self.n_agents = n_agents
        self.max_days = days
        self.seed = seed
        self.current_day = 0
        self.curves = GLOBAL_CURVES

        # Populate Agents
        self.agents_list: List[GamificationAgent] = []
        for i in range(n_agents):
            agent = GamificationAgent(
                model=self,
                unique_id=i + 1,
                curve_name=curve_name,
                config=config,
                seed=seed,
            )
            self.agents_list.append(agent)

        # Mesa DataCollector
        self.datacollector = mesa.DataCollector(
            model_reporters={
                "active_agents": lambda m: sum(1 for a in m.agents_list if a.is_active),
                "retention_rate": lambda m: sum(1 for a in m.agents_list if a.is_active) / float(m.n_agents),
                "mean_level": lambda m: float(np.mean([a.level for a in m.agents_list if a.is_active])) if any(a.is_active for a in m.agents_list) else 0.0,
                "mean_quests": lambda m: float(np.mean([a.total_quests_completed for a in m.agents_list])),
                "mean_grind_fatigue": lambda m: float(np.mean([a.grind_fatigue for a in m.agents_list if a.is_active])) if any(a.is_active for a in m.agents_list) else 0.0,
            }
        )

    def step(self) -> None:
        self.datacollector.collect(self)
        for agent in self.agents_list:
            agent.step()
        self.current_day += 1

    def run_model(self) -> pd.DataFrame:
        for _ in range(self.max_days):
            self.step()
        # Final step collection
        self.datacollector.collect(self)
        return self.datacollector.get_model_vars_dataframe()
