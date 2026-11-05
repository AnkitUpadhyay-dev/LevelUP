"""
Predictive and Survival Models for Adherence and Relapse Prediction.

Includes:
1. Naive Baselines (Tomorrow=Today, 7-day Rolling Mean)
2. Calibrated Logistic Regression (Platt Scaling)
3. Gradient Boosted Decision Trees (HistGradientBoosting / LightGBM)
4. Survival Analysis (Kaplan-Meier and Cox Proportional Hazards via lifelines)
5. Statistical Evaluation: PR-AUC, ROC-AUC, Brier Score, F1, and Bootstrap 95% CIs.
"""
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_recall_curve,
)
from lifelines import KaplanMeierFitter, CoxPHFitter

from app.research.adherence.features import FEATURE_COLUMNS


@dataclass
class MetricSummary:
    metric_name: str
    estimate: float
    ci_lower: float
    ci_upper: float


def bootstrap_metric_ci(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    metric_fn: Any,
    n_bootstrap: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> Tuple[float, float, float]:
    """
    Computes point estimate and 95% empirical bootstrap confidence interval.
    """
    rng = np.random.default_rng(seed)
    n = len(y_true)
    if n == 0:
        return 0.0, 0.0, 0.0

    try:
        point_est = float(metric_fn(y_true, y_prob))
    except Exception:
        return 0.0, 0.0, 0.0

    boot_scores = []
    for _ in range(n_bootstrap):
        idx = rng.integers(0, n, size=n)
        yt_sample = y_true[idx]
        # Skip if sample contains only 1 class
        if len(np.unique(yt_sample)) < 2:
            continue
        try:
            score = metric_fn(yt_sample, y_prob[idx])
            boot_scores.append(score)
        except Exception:
            continue

    if not boot_scores:
        return point_est, point_est, point_est

    lower = float(np.percentile(boot_scores, 100 * (alpha / 2.0)))
    upper = float(np.percentile(boot_scores, 100 * (1.0 - alpha / 2.0)))
    return point_est, lower, upper


class NaiveTodayBaseline:
    """Predicts tomorrow's miss probability as: 1.0 - yesterday's completion rate."""

    def fit(self, X: np.ndarray, y: np.ndarray) -> "NaiveTodayBaseline":
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        # lag_1_completion_rate is column 0
        lag_1 = X[:, 0]
        p_miss = np.clip(1.0 - lag_1, 0.01, 0.99)
        return np.column_stack([1.0 - p_miss, p_miss])


class Rolling7dBaseline:
    """Predicts tomorrow's miss probability as: 1.0 - rolling_7d_completion_rate."""

    def fit(self, X: np.ndarray, y: np.ndarray) -> "Rolling7dBaseline":
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        # rolling_7d_completion_rate is column 8
        r7 = X[:, 8]
        p_miss = np.clip(1.0 - r7, 0.01, 0.99)
        return np.column_stack([1.0 - p_miss, p_miss])


class CalibratedLogisticModel:
    """L2 Regularized Logistic Regression with StandardScaler and Platt calibration."""

    def __init__(self, C: float = 1.0, random_state: int = 42):
        self.scaler = StandardScaler()
        self.base_lr = LogisticRegression(C=C, max_iter=1000, random_state=random_state)
        self.calibrated_model: Optional[CalibratedClassifierCV] = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "CalibratedLogisticModel":
        X_scaled = self.scaler.fit_transform(X)
        self.calibrated_model = CalibratedClassifierCV(estimator=self.base_lr, method="sigmoid", cv=3)
        self.calibrated_model.fit(X_scaled, y)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X_scaled = self.scaler.transform(X)
        if self.calibrated_model is not None:
            return self.calibrated_model.predict_proba(X_scaled)
        return self.base_lr.predict_proba(X_scaled)


class GradientBoostingAdherenceModel:
    """HistGradientBoostingClassifier with balanced learning parameters."""

    def __init__(self, max_iter: int = 100, learning_rate: float = 0.05, random_state: int = 42):
        self.model = HistGradientBoostingClassifier(
            max_iter=max_iter,
            learning_rate=learning_rate,
            random_state=random_state,
            min_samples_leaf=10,
        )

    def fit(self, X: np.ndarray, y: np.ndarray) -> "GradientBoostingAdherenceModel":
        self.model.fit(X, y)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(X)


class StreakSurvivalAnalyzer:
    """
    Survival Analysis module for streak duration modeling using Kaplan-Meier
    and Cox Proportional Hazards regression.
    """

    def __init__(self):
        self.kmf = KaplanMeierFitter()
        self.cph = CoxPHFitter(penalizer=0.1)

    def fit_kaplan_meier(
        self,
        durations: np.ndarray,
        event_observed: np.ndarray,
        label: str = "Overall Streak Survival",
    ) -> KaplanMeierFitter:
        self.kmf.fit(durations, event_observed=event_observed, label=label)
        return self.kmf

    def fit_cox_ph(
        self,
        survival_df: pd.DataFrame,
        duration_col: str = "streak_duration",
        event_col: str = "broken",
    ) -> CoxPHFitter:
        """
        Fits multivariable Cox Proportional Hazards model on streak duration.
        """
        self.cph.fit(survival_df, duration_col=duration_col, event_col=event_col)
        return self.cph


def find_optimal_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Selects probability threshold that maximizes F1 score."""
    precisions, recalls, thresholds = precision_recall_curve(y_true, y_prob)
    f1_scores = []
    for p, r in zip(precisions[:-1], recalls[:-1]):
        if (p + r) > 0:
            f1_scores.append(2 * p * r / (p + r))
        else:
            f1_scores.append(0.0)

    if not f1_scores:
        return 0.5
    best_idx = int(np.argmax(f1_scores))
    return float(thresholds[best_idx])


def evaluate_adherence_model(
    model: Any,
    X_test: np.ndarray,
    y_test: np.ndarray,
    model_name: str,
    n_bootstrap: int = 500,
    seed: int = 42,
) -> Dict[str, MetricSummary]:
    """
    Evaluates a model producing PR-AUC, ROC-AUC, Brier score, and F1 with 95% bootstrap CIs.
    """
    probs = model.predict_proba(X_test)[:, 1]

    # Metrics
    def f1_wrapper(yt, yp):
        thresh = find_optimal_threshold(y_test, probs)
        preds = (yp >= thresh).astype(int)
        return f1_score(yt, preds, zero_division=0)

    roc_est, roc_l, roc_u = bootstrap_metric_ci(y_test, probs, roc_auc_score, n_bootstrap=n_bootstrap, seed=seed)
    pr_est, pr_l, pr_u = bootstrap_metric_ci(y_test, probs, average_precision_score, n_bootstrap=n_bootstrap, seed=seed)
    brier_est, brier_l, brier_u = bootstrap_metric_ci(y_test, probs, brier_score_loss, n_bootstrap=n_bootstrap, seed=seed)
    f1_est, f1_l, f1_u = bootstrap_metric_ci(y_test, probs, f1_wrapper, n_bootstrap=n_bootstrap, seed=seed)

    return {
        "pr_auc": MetricSummary("PR-AUC", pr_est, pr_l, pr_u),
        "roc_auc": MetricSummary("ROC-AUC", roc_est, roc_l, roc_u),
        "brier_score": MetricSummary("Brier Score", brier_est, brier_l, brier_u),
        "f1_score": MetricSummary("F1 (optimal threshold)", f1_est, f1_l, f1_u),
    }
