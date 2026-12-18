from app.research.fatigue.models import FatigueLog
from app.research.fatigue.banister import (
    calculate_session_load,
    calculate_cognitive_load,
    banister_impulse_response,
    compute_ewma_metrics,
)
from app.research.fatigue.prescription import prescribe_adaptive_workout, SAFETY_DISCLAIMER
from app.research.fatigue.router import router as fatigue_router


def __getattr__(name: str):
    if name == "fit_banister_model":
        from app.research.fatigue.optimizer import fit_banister_model
        return fit_banister_model
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "FatigueLog",
    "calculate_session_load",
    "calculate_cognitive_load",
    "banister_impulse_response",
    "compute_ewma_metrics",
    "fit_banister_model",
    "prescribe_adaptive_workout",
    "SAFETY_DISCLAIMER",
    "fatigue_router",
]
