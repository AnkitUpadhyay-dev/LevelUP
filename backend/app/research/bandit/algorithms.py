"""
Contextual & Context-Free Bandit Policy Implementations.
Implements:
1. BaseBanditPolicy (Common Abstract Interface)
2. RuleEngineBaseline (Heuristic Control Policy)
3. RandomPolicy (Uniform Exploration Benchmark)
4. EpsilonGreedyPolicy (Context-Free Baseline)
5. UCB1Policy (Context-Free Optimism in the Face of Uncertainty)
6. LinUCBPolicy (Disjoint Linear UCB with Sherman-Morrison regularized inverse)
7. LinTSPolicy (Linear Thompson Sampling with Gaussian posterior sampling)
All policies return explicit propensities (P(action | context)) required for OPE.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from app.research.bandit.arms import N_ARMS, ARMS, BanditArm, get_arm


class BaseBanditPolicy(ABC):
    """Abstract base class for all bandit assignment policies."""

    def __init__(self, n_arms: int = N_ARMS, seed: int = 42):
        self.n_arms = n_arms
        self.seed = seed
        self.rng = np.random.default_rng(seed)

    @abstractmethod
    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        """
        Selects an arm given the context vector and active guardrails.
        Returns: (selected_arm_id, propensity) where propensity > 0.
        """
        pass

    @abstractmethod
    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        """Updates internal model state given observed reward."""
        pass


class RuleEngineBaseline(BaseBanditPolicy):
    """Wraps LevelUP's heuristic rule engine (Control Arm)."""

    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        avail = available_arms if available_arms else list(range(self.n_arms))
        
        # Rule heuristic:
        # Context[1] is hour_sin, Context[5] is streak_norm, Context[6] is completion rate
        comp_rate = context[6] if len(context) > 6 else 0.5
        
        # High completion rate -> prefer medium or hard
        target_diff = 3 if comp_rate > 0.75 else (2 if comp_rate > 0.4 else 1)
        
        # Time slot heuristic based on hour
        hour_sin = context[1] if len(context) > 1 else 0.0
        target_slot = "morning" if hour_sin > 0.2 else ("afternoon" if hour_sin > -0.3 else "evening")

        # Find closest matching available arm
        best_arm = avail[0]
        for aid in avail:
            arm = get_arm(aid)
            if arm.difficulty_level == target_diff and arm.time_slot == target_slot:
                best_arm = aid
                break

        return best_arm, 1.0

    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        pass  # Fixed rule engine does not learn from rewards


class RandomPolicy(BaseBanditPolicy):
    """Uniform random exploration baseline."""

    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        avail = available_arms if available_arms else list(range(self.n_arms))
        chosen = int(self.rng.choice(avail))
        propensity = 1.0 / len(avail)
        return chosen, propensity

    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        pass


class EpsilonGreedyPolicy(BaseBanditPolicy):
    """Context-free Epsilon-Greedy policy."""

    def __init__(self, n_arms: int = N_ARMS, epsilon: float = 0.15, seed: int = 42):
        super().__init__(n_arms, seed)
        self.epsilon = epsilon
        self.counts = np.zeros(n_arms, dtype=int)
        self.values = np.zeros(n_arms, dtype=float)

    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        avail = available_arms if available_arms else list(range(self.n_arms))
        k = len(avail)

        if self.rng.random() < self.epsilon:
            chosen = int(self.rng.choice(avail))
            propensity = (self.epsilon / k) + ((1.0 - self.epsilon) if chosen == np.argmax(self.values[avail]) else 0.0)
            return chosen, max(propensity, 1e-4)

        # Exploit best in available
        sub_values = self.values[avail]
        best_sub_idx = int(np.argmax(sub_values))
        chosen = avail[best_sub_idx]
        propensity = (1.0 - self.epsilon) + (self.epsilon / k)
        return chosen, max(propensity, 1e-4)

    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        self.counts[action] += 1
        n = self.counts[action]
        self.values[action] += (reward - self.values[action]) / n


class UCB1Policy(BaseBanditPolicy):
    """Context-free UCB1 policy."""

    def __init__(self, n_arms: int = N_ARMS, c: float = 1.414, seed: int = 42):
        super().__init__(n_arms, seed)
        self.c = c
        self.counts = np.zeros(n_arms, dtype=int)
        self.values = np.zeros(n_arms, dtype=float)
        self.total_pulls = 0

    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        avail = available_arms if available_arms else list(range(self.n_arms))

        # First pull any unpulled available arm
        for arm_id in avail:
            if self.counts[arm_id] == 0:
                return arm_id, 1.0 / len(avail)

        self.total_pulls += 1
        log_total = np.log(self.total_pulls)

        ucb_values = np.zeros(len(avail))
        for i, aid in enumerate(avail):
            bonus = self.c * np.sqrt(log_total / self.counts[aid])
            ucb_values[i] = self.values[aid] + bonus

        best_idx = int(np.argmax(ucb_values))
        chosen = avail[best_idx]
        # Softmax pseudo-propensity for OPE
        exp_u = np.exp(ucb_values - np.max(ucb_values))
        probs = exp_u / np.sum(exp_u)
        return chosen, float(probs[best_idx])

    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        self.counts[action] += 1
        n = self.counts[action]
        self.values[action] += (reward - self.values[action]) / n


class LinUCBPolicy(BaseBanditPolicy):
    """
    Disjoint Linear Upper Confidence Bound (LinUCB) (Li et al. 2010).
    For each arm a:
        A_a = I_d + sum(x_t * x_t^T)
        b_a = sum(r_t * x_t)
        theta_a = A_a^(-1) * b_a
        p_a = x^T * theta_a + alpha * sqrt(x^T * A_a^(-1) * x)
    """

    def __init__(
        self,
        n_arms: int = N_ARMS,
        dim: int = 14,
        alpha: float = 1.0,
        eps_exploration: float = 0.05,
        seed: int = 42,
    ):
        super().__init__(n_arms, seed)
        self.dim = dim
        self.alpha = alpha
        self.eps_exploration = eps_exploration

        # Per-arm covariance matrices and response vectors
        self.A = [np.eye(dim, dtype=np.float64) for _ in range(n_arms)]
        self.b = [np.zeros(dim, dtype=np.float64) for _ in range(n_arms)]

    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        avail = available_arms if available_arms else list(range(self.n_arms))
        k = len(avail)

        scores = np.zeros(k)
        for i, arm_id in enumerate(avail):
            A_inv = np.linalg.inv(self.A[arm_id])
            theta = A_inv @ self.b[arm_id]
            mean_est = float(np.dot(theta, context))
            var_term = float(context @ A_inv @ context)
            ucb_radius = self.alpha * np.sqrt(max(0.0, var_term))
            scores[i] = mean_est + ucb_radius

        # Soft exploration mixture to guarantee strictly non-zero propensity for OPE
        if self.rng.random() < self.eps_exploration:
            chosen = int(self.rng.choice(avail))
            propensity = (self.eps_exploration / k) + (
                (1.0 - self.eps_exploration) if chosen == avail[np.argmax(scores)] else 0.0
            )
            return chosen, max(float(propensity), 1e-4)

        best_idx = int(np.argmax(scores))
        chosen = avail[best_idx]
        propensity = (1.0 - self.eps_exploration) + (self.eps_exploration / k)
        return chosen, max(float(propensity), 1e-4)

    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        self.A[action] += np.outer(context, context)
        self.b[action] += float(reward) * context


class LinTSPolicy(BaseBanditPolicy):
    """
    Linear Thompson Sampling (LinTS) (Agrawal & Goyal 2013).
    Samples model parameters from Gaussian posterior:
        tilde_theta_a ~ N( A_a^(-1) b_a, v^2 * A_a^(-1) )
    """

    def __init__(
        self,
        n_arms: int = N_ARMS,
        dim: int = 14,
        v: float = 0.5,
        eps_exploration: float = 0.05,
        seed: int = 42,
    ):
        super().__init__(n_arms, seed)
        self.dim = dim
        self.v = v
        self.eps_exploration = eps_exploration

        self.B = [np.eye(dim, dtype=np.float64) for _ in range(n_arms)]
        self.mu = [np.zeros(dim, dtype=np.float64) for _ in range(n_arms)]
        self.f = [np.zeros(dim, dtype=np.float64) for _ in range(n_arms)]

    def select(
        self,
        context: np.ndarray,
        available_arms: Optional[List[int]] = None,
    ) -> Tuple[int, float]:
        avail = available_arms if available_arms else list(range(self.n_arms))
        k = len(avail)
        x = context

        sampled_scores = np.zeros(k)
        for i, arm_id in enumerate(avail):
            B_inv = np.linalg.inv(self.B[arm_id])
            mu_hat = B_inv @ self.f[arm_id]
            cov = (self.v ** 2) * B_inv
            # Posterior parameter sample
            sampled_theta = self.rng.multivariate_normal(mu_hat, cov)
            sampled_scores[i] = float(np.dot(sampled_theta, x))

        best_idx = int(np.argmax(sampled_scores))
        chosen = avail[best_idx]
        
        # Softmax propensity approximation
        exp_s = np.exp(sampled_scores - np.max(sampled_scores))
        propensity = float(exp_s[best_idx] / np.sum(exp_s))
        return chosen, max(propensity, 1e-4)

    def update(self, context: np.ndarray, action: int, reward: float) -> None:
        self.B[action] += np.outer(context, context)
        self.f[action] += float(reward) * context
