from app.research.bandit.arms import ARMS, N_ARMS, BanditArm, get_arm
from app.research.bandit.context import build_context_vector, context_to_dict
from app.research.bandit.guardrails import apply_guardrails
from app.research.bandit.reward import compute_reward
from app.research.bandit.algorithms import (
    BaseBanditPolicy,
    RuleEngineBaseline,
    RandomPolicy,
    EpsilonGreedyPolicy,
    UCB1Policy,
    LinUCBPolicy,
    LinTSPolicy,
)
from app.research.bandit.router import router as bandit_router


def __getattr__(name: str):
    if name == "OffPolicyEvaluator":
        from app.research.bandit.ope import OffPolicyEvaluator
        return OffPolicyEvaluator
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "ARMS",
    "N_ARMS",
    "BanditArm",
    "get_arm",
    "build_context_vector",
    "context_to_dict",
    "apply_guardrails",
    "compute_reward",
    "BaseBanditPolicy",
    "RuleEngineBaseline",
    "RandomPolicy",
    "EpsilonGreedyPolicy",
    "UCB1Policy",
    "LinUCBPolicy",
    "LinTSPolicy",
    "OffPolicyEvaluator",
    "bandit_router",
]
