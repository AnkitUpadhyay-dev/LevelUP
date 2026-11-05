"""
Reward Functions for Multi-Armed Contextual Bandits.
Implements:
1. Binary Completion Reward (Default): r in {0.0, 1.0}
2. Shaped Multi-Objective Reward: Incentivizes progressive challenge while penalizing overload & skips.
"""
from typing import Dict, Any, Optional


def compute_reward(
    completed: bool,
    difficulty: int = 1,
    shaped: bool = False,
    is_overloaded: bool = False,
) -> float:
    """
    Computes scalar reward r for policy updates.
    
    Binary Mode (Default):
        r = 1.0 if completed else 0.0
        
    Shaped Mode:
        r = (completed * diff_multiplier) - skip_penalty - overload_penalty
        - Easy (diff 1): 1.0
        - Medium (diff 2): 1.5
        - Hard (diff 3): 2.2
        - Skip penalty: -0.35
        - Overload penalty: -0.50 if assigned during high acute fatigue
    """
    if not shaped:
        return 1.0 if completed else 0.0

    if completed:
        weights = {1: 1.0, 2: 1.5, 3: 2.2}
        base = weights.get(difficulty, 1.0)
        return float(round(base, 2))
    else:
        penalty = -0.35
        if is_overloaded:
            penalty -= 0.50
        return float(round(penalty, 2))
