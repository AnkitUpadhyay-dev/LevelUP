"""
MABWiser Cross-Validation Adapter.
Wraps the MABWiser industry library (LearningPolicy.LinUCB and EpsilonGreedy)
to cross-validate our pure numpy implementations against an external reference.
"""
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd

try:
    from mabwiser.mab import MAB, LearningPolicy, NeighborhoodPolicy
    HAS_MABWISER = True
except ImportError:
    HAS_MABWISER = False

from app.research.bandit.arms import N_ARMS
from app.research.bandit.algorithms import BaseBanditPolicy


class MABWiserLinUCBAdapter(BaseBanditPolicy):
    """MABWiser LinUCB wrapper for algorithm verification."""

    def __init__(self, n_arms: int = N_ARMS, alpha: float = 1.0, seed: int = 42):
        super().__init__(n_arms, seed)
        if not HAS_MABWISER:
            raise ImportError("mabwiser is not installed. Please install mabwiser>=2.7.0.")

        self.arm_list = list(range(n_arms))
        self.alpha = alpha
        self.mab = MAB(
            arms=self.arm_list,
            learning_policy=LearningPolicy.LinUCB(alpha=alpha),
            seed=seed,
        )
        self.fitted = False
        self.context_history = []
        self.arm_history = []
        self.reward_history = []

    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        avail = available_arms if available_arms else self.arm_list

        if not self.fitted:
            # Cold-start uniform exploration before first fit
            chosen = int(self.rng.choice(avail))
            return chosen, 1.0 / len(avail)

        df_ctx = pd.DataFrame([context])
        preds = self.mab.predict_expectations(df_ctx)
        
        # Filter predictions to available arms
        arm_preds = preds[0] if isinstance(preds, list) else preds
        avail_scores = {aid: arm_preds.get(aid, -1e9) for aid in avail}
        best_arm = max(avail_scores, key=avail_scores.get)
        
        return best_arm, 0.90

    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        self.context_history.append(context)
        self.arm_history.append(action)
        self.reward_history.append(reward)

        # Batch refit MABWiser model
        df_contexts = pd.DataFrame(self.context_history)
        decisions = pd.Series(self.arm_history)
        rewards = pd.Series(self.reward_history)

        self.mab.fit(decisions=decisions, rewards=rewards, contexts=df_contexts)
        self.fitted = True
