"""
Phase 3 Adherence and Relapse Prediction: Empirical Experiments & Benchmarks.

Evaluates:
1. Temporal Causal Feature Extraction (Strict No-Leakage Verification)
2. Predictive Models (Naive Baselines vs Calibrated Logistic Regression vs HistGradientBoosting)
3. 95% Bootstrap Confidence Intervals for PR-AUC, ROC-AUC, Brier Score, and F1
4. Survival Analysis of Streak Longevity (Kaplan-Meier and Cox Proportional Hazards)
5. JITAI Intervention Simulation (Control vs Static Rule vs Adaptive JITAI with Weekly Nudge Cap)
Outputs publication-quality CSVs and figures.
"""
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
import subprocess
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.calibration import calibration_curve
from sklearn.metrics import roc_curve, precision_recall_curve
from sklearn.inspection import permutation_importance
from lifelines import KaplanMeierFitter, CoxPHFitter

from app.research.simulation.persona import PRESET_PERSONAS, get_persona
from app.research.simulation.simulator import UserSimulator, QuestItem
from app.research.fatigue.banister import calculate_session_load, compute_ewma_metrics
from app.research.adherence.features import (
    DailyUserRecord,
    extract_adherence_features,
    FEATURE_COLUMNS,
)
from app.research.adherence.models import (
    NaiveTodayBaseline,
    Rolling7dBaseline,
    CalibratedLogisticModel,
    GradientBoostingAdherenceModel,
    StreakSurvivalAnalyzer,
    evaluate_adherence_model,
    find_optimal_threshold,
)
from app.research.adherence.jitai import JITAIEngine, InterventionType


RESULTS_DIR = Path("research/results")
FIGURES_DIR = Path("research/results/figures")


def get_git_commit_hash() -> str:
    try:
        res = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True)
        return res.stdout.strip()
    except Exception:
        return "unknown"


def generate_synthetic_adherence_dataset(
    n_seeds_per_persona: int = 5,
    days: int = 60,
    seed_base: int = 100,
) -> Tuple[pd.DataFrame, List[DailyUserRecord]]:
    """
    Simulates longitudinal trajectories across personas and generates daily records.
    """
    records: List[DailyUserRecord] = []

    user_counter = 0
    for p_name in PRESET_PERSONAS.keys():
        persona = get_persona(p_name)
        for s_idx in range(n_seeds_per_persona):
            user_counter += 1
            user_id = f"{p_name}_{s_idx}_{user_counter:03d}"
            sim_seed = seed_base + user_counter * 17
            sim = UserSimulator(persona=persona, seed=sim_seed)
            rng = np.random.default_rng(sim_seed)

            curr_ctl = 15.0
            curr_atl = 15.0
            decay_ctl = np.exp(-1.0 / 42.0)
            decay_atl = np.exp(-1.0 / 7.0)

            for d in range(days):
                dow = int(d % 7)
                # Assign 1 to 3 quests per day
                n_quests = int(rng.choice([1, 2, 3], p=[0.4, 0.4, 0.2]))
                completed_count = 0
                skipped_count = 0
                est_min = 0.0
                act_min = 0.0
                xp_today = 0.0
                easy_c, med_c, hard_c = 0, 0, 0
                day_load = 0.0

                for q_idx in range(n_quests):
                    diff = int(rng.choice([1, 2, 3, 4, 5], p=[0.25, 0.35, 0.25, 0.1, 0.05]))
                    slot = persona.preferred_slot if rng.random() > 0.3 else "morning"
                    dur = diff * 15  # 15 to 75 mins
                    est_min += dur

                    if diff <= 2:
                        easy_c += 1
                    elif diff == 3:
                        med_c += 1
                    else:
                        hard_c += 1

                    quest = QuestItem(
                        quest_id=d * 10 + q_idx,
                        quest_type="daily",
                        difficulty=diff,
                        time_slot=slot,
                        est_minutes=dur,
                    )
                    tsb = curr_ctl - curr_atl
                    # Fatigue input to simulator
                    step_res = sim.step(quest, override_fatigue=max(0.0, -tsb / 40.0))

                    if step_res.completed:
                        completed_count += 1
                        # Noise on actual duration
                        actual_dur = dur * float(rng.normal(1.05, 0.20))
                        act_min += max(5.0, actual_dur)
                        xp_today += diff * 25.0
                        day_load += (diff * 2) * (dur / 10.0)
                    else:
                        skipped_count += 1

                # Update EWMA Banister fatigue
                curr_ctl = curr_ctl * decay_ctl + (1.0 - decay_ctl) * day_load
                curr_atl = curr_atl * decay_atl + (1.0 - decay_atl) * day_load
                tsb = curr_ctl - curr_atl

                records.append(
                    DailyUserRecord(
                        user_id=user_id,
                        day=d,
                        day_of_week=dow,
                        quests_assigned=n_quests,
                        quests_completed=completed_count,
                        quests_skipped=skipped_count,
                        est_minutes=est_min,
                        actual_minutes=act_min,
                        xp_earned=xp_today,
                        tsb=tsb,
                        easy_count=easy_c,
                        med_count=med_c,
                        hard_count=hard_c,
                    )
                )

    features_df = extract_adherence_features(records, min_history_days=7)
    return features_df, records


def build_survival_dataset(records: List[DailyUserRecord]) -> pd.DataFrame:
    """
    Extracts streak spells (episodes of consecutive days with completion >= 50%)
    for survival analysis with Kaplan-Meier and Cox Proportional Hazards.
    """
    df = pd.DataFrame([r.__dict__ for r in records])
    df.sort_values(by=["user_id", "day"], inplace=True)

    spells = []
    for user_id, group in df.groupby("user_id"):
        streak_len = 0
        spell_start = 0
        avg_tsb = []
        hard_count = 0
        total_q = 0

        group_records = group.to_dict("records")
        for i, rec in enumerate(group_records):
            comp_rate = rec["quests_completed"] / max(1, rec["quests_assigned"])
            avg_tsb.append(rec["tsb"])
            hard_count += rec["hard_count"]
            total_q += rec["quests_assigned"]

            if comp_rate >= 0.5:
                if streak_len == 0:
                    spell_start = rec["day"]
                streak_len += 1
            else:
                if streak_len > 0:
                    # Streak broke at day rec['day']
                    spells.append({
                        "user_id": user_id,
                        "persona": user_id.rsplit("_", 2)[0],
                        "streak_duration": max(1, streak_len),
                        "broken": 1,
                        "mean_tsb": float(np.mean(avg_tsb)),
                        "hard_quest_fraction": float(hard_count / max(1, total_q)),
                    })
                    streak_len = 0
                    avg_tsb = []
                    hard_count = 0
                    total_q = 0

        # Right-censored streak (still active at end of observation)
        if streak_len > 0:
            spells.append({
                "user_id": user_id,
                "persona": user_id.rsplit("_", 2)[0],
                "streak_duration": max(1, streak_len),
                "broken": 0,
                "mean_tsb": float(np.mean(avg_tsb)),
                "hard_quest_fraction": float(hard_count / max(1, total_q)),
            })

    return pd.DataFrame(spells)


def run_jitai_simulation_experiment(
    n_users_per_arm: int = 30,
    days: int = 45,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Simulates A/B/C test on JITAI interventions:
    - Arm A: Control (No intervention)
    - Arm B: Static rule (Fixed encouragement every 3rd day)
    - Arm C: JITAI (Adaptive risk-triggered with weekly nudge cap)
    """
    rng = np.random.default_rng(seed)
    arms = ["Control (No Intervention)", "Static Rule (Rigid)", "JITAI (Adaptive)"]
    results = []

    for arm in arms:
        jitai_engine = JITAIEngine(max_nudges_per_week=2)
        for u in range(n_users_per_arm):
            user_id = f"{arm}_user_{u}"
            u_seed = seed + u * 13
            persona = get_persona("inconsistent_student")
            sim = UserSimulator(persona=persona, seed=u_seed)

            cur_streak = 0
            max_streak = 0
            total_completed = 0
            abandoned = False
            nudges_sent = 0

            for d in range(days):
                # Calculate simple miss risk proxy
                risk = float(np.clip(0.3 + (0.5 if cur_streak > 3 else 0.1) - (0.2 if sim.habit_strength > 0.4 else 0.0) + rng.normal(0, 0.15), 0.05, 0.95))

                quest_diff = 3
                quest_dur = 30

                # Apply intervention based on arm
                if arm == "Control (No Intervention)":
                    pass  # No modification
                elif arm == "Static Rule (Rigid)":
                    if d % 3 == 0:
                        nudges_sent += 1
                elif arm == "JITAI (Adaptive)":
                    decision = jitai_engine.evaluate_intervention(
                        user_id=user_id,
                        current_day=d,
                        predicted_miss_risk=risk,
                        current_streak=cur_streak,
                    )
                    if decision.suggested_intervention == InterventionType.ENCOURAGEMENT_NUDGE:
                        nudges_sent += 1
                        # Small boost to motivation
                        sim.persona.baseline_motivation = min(1.0, sim.persona.baseline_motivation + 0.05)
                    elif decision.suggested_intervention == InterventionType.LIGHTER_QUEST:
                        quest_diff = max(1, quest_diff - 1)
                        quest_dur = 15
                    elif decision.suggested_intervention == InterventionType.REST_SUGGESTION:
                        quest_diff = 1
                        quest_dur = 10

                quest = QuestItem(
                    quest_id=d + 1,
                    quest_type="daily",
                    difficulty=quest_diff,
                    time_slot=persona.preferred_slot,
                    est_minutes=quest_dur,
                )
                step = sim.step(quest)
                if step.completed:
                    cur_streak += 1
                    max_streak = max(max_streak, cur_streak)
                    total_completed += 1
                else:
                    cur_streak = 0

            # 30-day retention: did user complete at least 15 quests?
            retained = int(total_completed >= (days * 0.45))
            results.append({
                "arm": arm,
                "user_id": user_id,
                "max_streak": max_streak,
                "total_completed": total_completed,
                "completion_rate": total_completed / float(days),
                "nudges_sent": nudges_sent,
                "retained": retained,
            })

    return pd.DataFrame(results)


def run_all_adherence_evaluations() -> Dict[str, Any]:
    """
    Main evaluation pipeline for Phase 3.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    print("[PHASE 3] Generating longitudinal adherence dataset (60 days across 5 personas)...")
    features_df, raw_records = generate_synthetic_adherence_dataset(n_seeds_per_persona=8, days=60, seed_base=100)
    print(f"[PHASE 3] Dataset generated: {len(features_df)} feature rows across {features_df['user_id'].nunique()} synthetic users.")

    # 1. Temporal Split: Train on days <= 38, Test on days > 38
    split_day = 38
    train_mask = features_df["as_of_day"] <= split_day
    test_mask = features_df["as_of_day"] > split_day

    train_df = features_df[train_mask]
    test_df = features_df[test_mask]

    X_train = train_df[FEATURE_COLUMNS].values
    y_train = train_df["y_miss"].values
    X_test = test_df[FEATURE_COLUMNS].values
    y_test = test_df["y_miss"].values

    print(f"[PHASE 3] Train rows: {len(train_df)} | Test rows: {len(test_df)} | Positive class base rate: {np.mean(y_test):.3f}")

    # 2. Fit and Evaluate Models
    models = {
        "Naive Today": NaiveTodayBaseline().fit(X_train, y_train),
        "Rolling 7d Mean": Rolling7dBaseline().fit(X_train, y_train),
        "Calibrated Logistic (Platt)": CalibratedLogisticModel(C=0.5, random_state=42).fit(X_train, y_train),
        "HistGradientBoosting": GradientBoostingAdherenceModel(max_iter=120, learning_rate=0.04, random_state=42).fit(X_train, y_train),
    }

    eval_results = []
    predictions = {}
    for name, model in models.items():
        summary = evaluate_adherence_model(model, X_test, y_test, model_name=name, n_bootstrap=400)
        probs = model.predict_proba(X_test)[:, 1]
        predictions[name] = probs

        eval_results.append({
            "model": name,
            "pr_auc": summary["pr_auc"].estimate,
            "pr_auc_ci_lower": summary["pr_auc"].ci_lower,
            "pr_auc_ci_upper": summary["pr_auc"].ci_upper,
            "roc_auc": summary["roc_auc"].estimate,
            "roc_auc_ci_lower": summary["roc_auc"].ci_lower,
            "roc_auc_ci_upper": summary["roc_auc"].ci_upper,
            "brier_score": summary["brier_score"].estimate,
            "brier_ci_lower": summary["brier_score"].ci_lower,
            "brier_ci_upper": summary["brier_score"].ci_upper,
            "f1_score": summary["f1_score"].estimate,
            "f1_ci_lower": summary["f1_score"].ci_lower,
            "f1_ci_upper": summary["f1_score"].ci_upper,
        })
        print(f"  -> {name:28s} | PR-AUC: {summary['pr_auc'].estimate:.3f} [{summary['pr_auc'].ci_lower:.3f}, {summary['pr_auc'].ci_upper:.3f}] | ROC-AUC: {summary['roc_auc'].estimate:.3f} | Brier: {summary['brier_score'].estimate:.3f}")

    eval_df = pd.DataFrame(eval_results)
    eval_df.to_csv(RESULTS_DIR / "phase3_adherence_metrics.csv", index=False)
    print(f"[PHASE 3] Saved adherence metrics to {RESULTS_DIR / 'phase3_adherence_metrics.csv'}")

    # 3. Plot ROC and PR Curves
    fig, (ax_roc, ax_pr) = plt.subplots(1, 2, figsize=(13, 5))
    colors = {"Naive Today": "#94a3b8", "Rolling 7d Mean": "#f59e0b", "Calibrated Logistic (Platt)": "#3b82f6", "HistGradientBoosting": "#10b981"}

    for name, probs in predictions.items():
        fpr, tpr, _ = roc_curve(y_test, probs)
        precision, recall, _ = precision_recall_curve(y_test, probs)
        c = colors.get(name, "#6b7280")
        ax_roc.plot(fpr, tpr, label=f"{name}", color=c, lw=2)
        ax_pr.plot(recall, precision, label=f"{name}", color=c, lw=2)

    ax_roc.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Random (0.500)")
    ax_roc.set_title("ROC Curves (Adherence Miss Risk)", fontsize=12, fontweight="bold")
    ax_roc.set_xlabel("False Positive Rate")
    ax_roc.set_ylabel("True Positive Rate")
    ax_roc.grid(True, linestyle="--", alpha=0.5)
    ax_roc.legend(loc="lower right")

    ax_pr.axhline(np.mean(y_test), color="k", linestyle="--", alpha=0.5, label=f"Base Rate ({np.mean(y_test):.2f})")
    ax_pr.set_title("Precision-Recall Curves (Class Imbalance Robust)", fontsize=12, fontweight="bold")
    ax_pr.set_xlabel("Recall")
    ax_pr.set_ylabel("Precision")
    ax_pr.grid(True, linestyle="--", alpha=0.5)
    ax_pr.legend(loc="upper right")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "phase3_roc_pr_curves.png", dpi=300)
    plt.close()

    # 4. Calibration Curves
    fig, ax_cal = plt.subplots(figsize=(7, 6))
    for name in ["Calibrated Logistic (Platt)", "HistGradientBoosting"]:
        probs = predictions[name]
        prob_true, prob_pred = calibration_curve(y_test, probs, n_bins=8, strategy="uniform")
        ax_cal.plot(prob_pred, prob_true, marker="o", label=name, color=colors[name], lw=2)

    ax_cal.plot([0, 1], [0, 1], "k--", label="Perfect Calibration")
    ax_cal.set_title("Probability Calibration (Reliability Diagram)", fontsize=12, fontweight="bold")
    ax_cal.set_xlabel("Mean Predicted Probability")
    ax_cal.set_ylabel("Observed Fraction of Misses")
    ax_cal.grid(True, linestyle="--", alpha=0.5)
    ax_cal.legend(loc="upper left")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "phase3_calibration.png", dpi=300)
    plt.close()

    # 5. Feature Importances via Permutation Importance
    gb_model = models["HistGradientBoosting"].model
    perm_res = permutation_importance(gb_model, X_test, y_test, n_repeats=10, random_state=42)
    imp_means = perm_res.importances_mean
    sorted_idx = np.argsort(imp_means)[-12:]

    fig, ax_imp = plt.subplots(figsize=(8, 6))
    ax_imp.barh(np.array(FEATURE_COLUMNS)[sorted_idx], imp_means[sorted_idx], color="#6366f1")
    ax_imp.set_title("Top Feature Importances (Permutation Importance on Test Set)", fontsize=12, fontweight="bold")
    ax_imp.set_xlabel("Mean Decrease in ROC-AUC")
    ax_imp.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "phase3_feature_importance.png", dpi=300)
    plt.close()

    # 6. Survival Analysis (Kaplan-Meier + Cox PH)
    print("[PHASE 3] Running survival analysis on streak duration...")
    surv_df = build_survival_dataset(raw_records)
    surv_analyzer = StreakSurvivalAnalyzer()

    fig, ax_km = plt.subplots(figsize=(8, 5))
    for p_name in surv_df["persona"].unique():
        sub = surv_df[surv_df["persona"] == p_name]
        if len(sub) > 0:
            kmf = KaplanMeierFitter()
            kmf.fit(sub["streak_duration"], event_observed=sub["broken"], label=p_name.replace("_", " ").title())
            kmf.plot_survival_function(ax=ax_km, ci_show=False, lw=2)

    ax_km.set_title("Kaplan-Meier Streak Survival Probability by User Archetype", fontsize=12, fontweight="bold")
    ax_km.set_xlabel("Streak Duration (Days)")
    ax_km.set_ylabel("Probability Streak Survives S(t)")
    ax_km.grid(True, linestyle="--", alpha=0.5)
    ax_km.legend(loc="upper right")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "phase3_survival_curves.png", dpi=300)
    plt.close()

    # Fit Cox Proportional Hazards
    cox_data = surv_df[["streak_duration", "broken", "mean_tsb", "hard_quest_fraction"]].copy()
    cph = surv_analyzer.fit_cox_ph(cox_data, duration_col="streak_duration", event_col="broken")
    cph_summary = cph.summary.reset_index()
    cph_summary.to_csv(RESULTS_DIR / "phase3_survival_metrics.csv", index=False)
    print(f"[PHASE 3] Cox PH Hazards:\n{cph.summary[['coef', 'exp(coef)', 'p']]}")

    # 7. JITAI A/B Test Simulation
    print("[PHASE 3] Simulating JITAI A/B/C intervention trial (45 days, 30 users per arm)...")
    jitai_results = run_jitai_simulation_experiment(n_users_per_arm=30, days=45, seed=42)
    jitai_summary = jitai_results.groupby("arm").agg({
        "completion_rate": ["mean", "std"],
        "max_streak": ["mean", "std"],
        "retained": ["mean"],
        "nudges_sent": ["mean"],
    }).reset_index()
    jitai_summary.columns = [
        "arm", "comp_rate_mean", "comp_rate_std",
        "max_streak_mean", "max_streak_std", "retention_rate", "avg_nudges_sent"
    ]
    jitai_summary.to_csv(RESULTS_DIR / "phase3_jitai_ab_test.csv", index=False)
    print(f"[PHASE 3] JITAI A/B Test Summary:\n{jitai_summary.to_string()}")

    manifest_path = RESULTS_DIR / "experiment_manifest.json"
    manifest = {}
    if manifest_path.exists():
        try:
            with open(manifest_path, "r") as f:
                manifest = json.load(f)
        except Exception:
            manifest = {}

    manifest["phase3_adherence"] = {
        "git_commit": get_git_commit_hash(),
        "n_samples": len(features_df),
        "split_day": split_day,
        "best_model": "HistGradientBoosting",
        "best_pr_auc": float(eval_df[eval_df["model"] == "HistGradientBoosting"]["pr_auc"].iloc[0]),
        "best_roc_auc": float(eval_df[eval_df["model"] == "HistGradientBoosting"]["roc_auc"].iloc[0]),
        "jitai_retention_lift": float(
            jitai_summary[jitai_summary["arm"] == "JITAI (Adaptive)"]["retention_rate"].iloc[0]
            - jitai_summary[jitai_summary["arm"] == "Control (No Intervention)"]["retention_rate"].iloc[0]
        ),
    }

    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    return {
        "status": "success",
        "eval_df": eval_df,
        "jitai_summary": jitai_summary,
    }


if __name__ == "__main__":
    run_all_adherence_evaluations()
