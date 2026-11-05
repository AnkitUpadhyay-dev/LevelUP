"""
LevelUP Research Configuration & Feature Flags
Enables academic modules for personalized adaptive gamification.
All research features default to OFF for production safety.
"""
import os
import hashlib
from typing import Dict, Any

# Master feature flag
RESEARCH_ENABLED: bool = os.getenv("RESEARCH_ENABLED", "false").lower() in ("1", "true", "yes")

# Active Experiment Arm Assignment: 'control' (fixed rule engine) or 'treatment' (bandit)
DEFAULT_EXPERIMENT_ARM: str = os.getenv("RESEARCH_ARM", "control")

# Model versions
MODEL_VERSIONS: Dict[str, str] = {
    "bandit": "linucb_v1.0",
    "fatigue": "banister_v1.0",
    "adherence": "lgbm_v1.0",
    "gamification": "mesa_abm_v1.0",
}

# Salt for pseudonymization
PSEUDONYM_SALT: str = os.getenv("RESEARCH_SALT", "levelup_research_salt_2026")


def pseudonymize_user_id(user_id: int) -> str:
    """Creates a deterministic, non-reversible SHA-256 hash for research privacy."""
    payload = f"{user_id}:{PSEUDONYM_SALT}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]
