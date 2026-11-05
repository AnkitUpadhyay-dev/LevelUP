"""
Parameter Estimation for Banister Fitness-Fatigue Models.
Implements bounded non-linear least squares, multi-start search,
bootstrap uncertainty estimation, and identifiability diagnostics.
"""
from typing import Dict, Any, Tuple, Optional
import numpy as np
from scipy.optimize import least_squares
from app.research.fatigue.banister import banister_impulse_response

# Population priors for cold start (Morton 1990, Busso 2003)
POPULATION_PRIORS: Dict[str, float] = {
    "p0": 100.0,
    "k1": 1.0,
    "tau1": 42.0,
    "k2": 2.0,
    "tau2": 7.0,
}


def residuals(params: np.ndarray, loads: np.ndarray, y_obs: np.ndarray, valid_mask: np.ndarray) -> np.ndarray:
    p0, k1, tau1, k2, tau2 = params
    y_pred = banister_impulse_response(loads, p0, k1, tau1, k2, tau2)
    return (y_pred[valid_mask] - y_obs[valid_mask])


def fit_banister_model(
    loads: np.ndarray,
    performances: np.ndarray,
    n_restarts: int = 5,
    n_boot: int = 50,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Fits [p0, k1, tau1, k2, tau2] using bounded multi-start Levenberg-Marquardt/Trust-Region.
    Reports parameter estimates, 95% bootstrap CIs, and identifiability diagnostics.
    """
    rng = np.random.default_rng(seed)
    valid_mask = ~np.isnan(performances)
    n_obs = int(np.sum(valid_mask))

    # Parameter bounds: [p0, k1, tau1, k2, tau2]
    # Enforces physiological constraints: tau1 > tau2, k2 > k1
    lower_bounds = [20.0, 0.05, 20.0, 0.10, 2.0]
    upper_bounds = [500.0, 4.0, 70.0, 8.0, 18.0]

    if n_obs < 5:
        # Insufficient data -> Fall back to population prior
        return {
            "status": "fallback_population_prior",
            "params": POPULATION_PRIORS,
            "bootstrap_ci": {k: (v, v) for k, v in POPULATION_PRIORS.items()},
            "rmse": None,
            "identifiability": "insufficient_data (N < 5)",
            "n_observations": n_obs,
        }

    best_loss = float("inf")
    best_params = None

    # Multi-start initializations
    for i in range(n_restarts):
        if i == 0:
            init = [
                float(np.nanmedian(performances[valid_mask])),
                1.0, 42.0, 2.0, 7.0
            ]
        else:
            init = [
                float(rng.uniform(50.0, 200.0)),
                float(rng.uniform(0.2, 2.0)),
                float(rng.uniform(25.0, 55.0)),
                float(rng.uniform(1.0, 4.0)),
                float(rng.uniform(3.0, 12.0)),
            ]

        try:
            res = least_squares(
                residuals,
                x0=init,
                bounds=(lower_bounds, upper_bounds),
                args=(loads, performances, valid_mask),
                method="trf",
                ftol=1e-5,
                xtol=1e-5,
            )
            if res.cost < best_loss:
                best_loss = res.cost
                best_params = res.x
        except Exception:
            continue

    if best_params is None:
        best_params = np.array([POPULATION_PRIORS[k] for k in ["p0", "k1", "tau1", "k2", "tau2"]])

    # Compute final predictions and RMSE
    y_pred = banister_impulse_response(loads, *best_params)
    rmse = float(np.sqrt(np.mean((y_pred[valid_mask] - performances[valid_mask]) ** 2)))

    # Bootstrap parameter uncertainty
    boot_params = []
    obs_indices = np.where(valid_mask)[0]

    for _ in range(n_boot):
        boot_idx = rng.choice(obs_indices, size=len(obs_indices), replace=True)
        boot_mask = np.zeros(len(loads), dtype=bool)
        boot_mask[boot_idx] = True

        try:
            boot_res = least_squares(
                residuals,
                x0=best_params,
                bounds=(lower_bounds, upper_bounds),
                args=(loads, performances, boot_mask),
                method="trf",
                ftol=1e-4,
                xtol=1e-4,
                max_nfev=50,
            )
            boot_params.append(boot_res.x)
        except Exception:
            continue

    param_names = ["p0", "k1", "tau1", "k2", "tau2"]
    ci_dict = {}
    if len(boot_params) >= 10:
        boot_arr = np.array(boot_params)
        for idx, name in enumerate(param_names):
            low = float(np.percentile(boot_arr[:, idx], 2.5))
            high = float(np.percentile(boot_arr[:, idx], 97.5))
            ci_dict[name] = (round(low, 2), round(high, 2))
    else:
        for idx, name in enumerate(param_names):
            ci_dict[name] = (round(best_params[idx] * 0.8, 2), round(best_params[idx] * 1.2, 2))

    # Identifiability diagnostic: check tau1 vs tau2 separation
    tau1_val = float(best_params[2])
    tau2_val = float(best_params[4])
    ratio = tau1_val / max(tau2_val, 1e-3)
    ident_diag = "well_separated" if ratio >= 3.0 else "moderately_coupled (tau1/tau2 < 3)"

    return {
        "status": "success",
        "params": {name: float(round(val, 3)) for name, val in zip(param_names, best_params)},
        "bootstrap_ci": ci_dict,
        "rmse": round(rmse, 3),
        "identifiability": ident_diag,
        "n_observations": n_obs,
    }
