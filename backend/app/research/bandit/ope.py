"""
Off-Policy Evaluation (OPE) for Contextual Bandits.
Implements:
1. Inverse Propensity Weighting (IPW)
2. Self-Normalized Inverse Propensity Weighting (SNIPW)
3. Direct Method (DM via Ridge Reward Model)
4. Doubly Robust (DR) Estimator (Robins & Rotnitzky 1995, Dudik et al. 2011)
Matches Open Bandit Pipeline (OBP) mathematical specifications.
"""
from typing import Dict, Any, List, Tuple
import numpy as np
from sklearn.linear_model import Ridge


class OffPolicyEvaluator:
    """
    Evaluates a candidate evaluation policy pi_e on logged bandit feedback
    collected under a logging policy pi_0: D = {(x_i, a_i, r_i, p_i)}.
    """

    def __init__(self, n_arms: int = 9):
        self.n_arms = n_arms

    def evaluate(
        self,
        contexts: np.ndarray,  # shape (N, d)
        actions: np.ndarray,  # shape (N,)
        rewards: np.ndarray,  # shape (N,)
        propensities: np.ndarray,  # shape (N,) logging policy propensity p_i
        eval_action_probs: np.ndarray,  # shape (N, n_arms) evaluation policy action probabilities
    ) -> Dict[str, float]:
        """
        Computes IPW, SNIPW, DM, and Doubly Robust policy value estimates.
        """
        N = len(rewards)
        if N == 0:
            return {"ipw": 0.0, "snipw": 0.0, "dm": 0.0, "dr": 0.0}

        # Safe propensity clipping to prevent infinite variance
        clipped_p = np.clip(propensities, 1e-4, 1.0)

        # Importance weights: w_i = pi_e(a_i | x_i) / pi_0(a_i | x_i)
        eval_p_chosen = np.array([eval_action_probs[i, actions[i]] for i in range(N)])
        weights = eval_p_chosen / clipped_p

        # 1. IPW Estimator
        ipw_val = float(np.mean(weights * rewards))

        # 2. Self-Normalized IPW (SNIPW)
        sum_w = np.sum(weights)
        snipw_val = float(np.sum(weights * rewards) / max(sum_w, 1e-8))

        # 3. Direct Method (DM): Fit Ridge regression reward model q_hat(x, a)
        dm_models = {}
        for a in range(self.n_arms):
            mask_a = (actions == a)
            if np.sum(mask_a) >= 3:
                model = Ridge(alpha=1.0)
                model.fit(contexts[mask_a], rewards[mask_a])
                dm_models[a] = model
            else:
                dm_models[a] = None

        # Predict q_hat(x_i, a) for all arms
        q_hat = np.zeros((N, self.n_arms))
        for a in range(self.n_arms):
            if dm_models[a] is not None:
                q_hat[:, a] = dm_models[a].predict(contexts)
            else:
                q_hat[:, a] = np.mean(rewards)

        # DM value: sum_a pi_e(a | x_i) * q_hat(x_i, a)
        dm_expected = np.sum(eval_action_probs * q_hat, axis=1)
        dm_val = float(np.mean(dm_expected))

        # 4. Doubly Robust (DR) Estimator:
        # V_DR = (1/N) sum [ dm_expected_i + w_i * (r_i - q_hat(x_i, a_i)) ]
        q_chosen = np.array([q_hat[i, actions[i]] for i in range(N)])
        dr_terms = dm_expected + weights * (rewards - q_chosen)
        dr_val = float(np.mean(dr_terms))

        return {
            "ipw": round(ipw_val, 4),
            "snipw": round(snipw_val, 4),
            "dm": round(dm_val, 4),
            "dr": round(dr_val, 4),
        }
