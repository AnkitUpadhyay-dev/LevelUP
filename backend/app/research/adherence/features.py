"""
Feature Engineering for Adherence and Relapse Prediction.

Strictly Temporal Feature Generation (No Data Leakage):
Every feature row predicting Day t+1 is constructed strictly as of the end of Day t.
Under no circumstances are Day t+1 outcomes, completions, or durations included in features.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    import pandas as pd


FEATURE_COLUMNS = [
    "lag_1_completion_rate",
    "lag_2_completion_rate",
    "lag_3_completion_rate",
    "lag_4_completion_rate",
    "lag_5_completion_rate",
    "lag_6_completion_rate",
    "lag_7_completion_rate",
    "rolling_3d_completion_rate",
    "rolling_7d_completion_rate",
    "rolling_14d_completion_rate",
    "rolling_3d_skip_rate",
    "rolling_7d_skip_rate",
    "rolling_14d_skip_rate",
    "current_streak",
    "days_since_last_completion",
    "tomorrow_dow_sin",
    "tomorrow_dow_cos",
    "tomorrow_planned_load",
    "overrun_ratio",
    "difficulty_mix_easy",
    "difficulty_mix_medium",
    "difficulty_mix_hard",
    "readiness_tsb",
    "xp_velocity",
]


@dataclass
class DailyUserRecord:
    user_id: str
    day: int  # 0, 1, 2, ...
    day_of_week: int  # 0 to 6
    quests_assigned: int
    quests_completed: int
    quests_skipped: int
    est_minutes: float
    actual_minutes: float
    xp_earned: float
    tsb: float = 0.0
    easy_count: int = 0
    med_count: int = 0
    hard_count: int = 0


def build_daily_records_from_events(events: List[Dict[str, Any]]) -> List[DailyUserRecord]:
    """
    Aggregates granular quest event dicts into structured daily user records.
    """
    import pandas as pd
    df = pd.DataFrame(events)
    if df.empty:
        return []

    # Ensure required columns
    for col in ["user_id", "day", "status", "est_minutes", "actual_minutes", "difficulty"]:
        if col not in df.columns:
            df[col] = 0

    records = []
    # Group by user_id and day
    grouped = df.groupby(["user_id", "day"])
    for (user_id, day), group in grouped:
        assigned = len(group)
        completed = int((group["status"] == "completed").sum())
        skipped = int((group["status"] == "skipped").sum())
        est_min = float(group["est_minutes"].fillna(30.0).sum())
        act_min = float(group["actual_minutes"].fillna(0.0).sum())
        xp = float(completed * 50.0)  # Standard XP proxy if not provided
        tsb = float(group["tsb"].iloc[0]) if "tsb" in group.columns else 0.0

        # Difficulty breakdown
        diffs = group["difficulty"].values
        easy_c = int((diffs <= 2).sum())
        med_c = int((diffs == 3).sum())
        hard_c = int((diffs >= 4).sum())

        dow = int(day % 7)
        records.append(
            DailyUserRecord(
                user_id=str(user_id),
                day=int(day),
                day_of_week=dow,
                quests_assigned=assigned,
                quests_completed=completed,
                quests_skipped=skipped,
                est_minutes=est_min,
                actual_minutes=act_min,
                xp_earned=xp,
                tsb=tsb,
                easy_count=easy_c,
                med_count=med_c,
                hard_count=hard_c,
            )
        )

    records.sort(key=lambda r: (r.user_id, r.day))
    return records


def extract_adherence_features(
    records: List[DailyUserRecord],
    min_history_days: int = 7,
) -> pd.DataFrame:
    """
    Constructs training/testing feature dataset from daily user records.
    Strictly causal / no-leakage:
    - To predict Day t+1 outcome, features use ONLY days <= t.
    - Future Day t+1 statistics are strictly isolated in targets: y_miss and y_break.
    """
    if not records:
        import pandas as pd
        return pd.DataFrame()

    # Organize records by user
    user_records: Dict[str, List[DailyUserRecord]] = {}
    for r in records:
        user_records.setdefault(r.user_id, []).append(r)

    rows = []

    for user_id, u_recs in user_records.items():
        # Sort by day
        u_recs.sort(key=lambda x: x.day)
        day_map = {r.day: r for r in u_recs}
        days = sorted(day_map.keys())

        # Track rolling streak
        streak = 0
        streak_by_day = {}
        for d in days:
            rec = day_map[d]
            comp_rate = rec.quests_completed / max(1, rec.quests_assigned)
            if comp_rate >= 0.5:
                streak += 1
            else:
                streak = 0
            streak_by_day[d] = streak

        # Now construct features predicting day t+1 for each t
        for idx in range(len(days) - 1):
            t = days[idx]
            tomorrow_day = days[idx + 1]

            # We only generate feature row if tomorrow is consecutive (t + 1)
            if tomorrow_day != t + 1:
                continue

            # Need at least some history
            if idx < min_history_days - 1:
                continue

            current_rec = day_map[t]
            tomorrow_rec = day_map[tomorrow_day]

            # 1. Past Lags (days t, t-1, ..., t-6)
            lags = []
            for lag_offset in range(7):
                past_d = t - lag_offset
                if past_d in day_map:
                    pr = day_map[past_d]
                    lags.append(pr.quests_completed / max(1, pr.quests_assigned))
                else:
                    lags.append(0.5)  # neutral imputation if unobserved

            # 2. Rolling Completion & Skip Rates
            # 3-day window: [t-2, t]
            window_3 = [day_map[d] for d in range(t - 2, t + 1) if d in day_map]
            r3_comp = np.mean([w.quests_completed / max(1, w.quests_assigned) for w in window_3])
            r3_skip = np.mean([w.quests_skipped / max(1, w.quests_assigned) for w in window_3])

            # 7-day window: [t-6, t]
            window_7 = [day_map[d] for d in range(t - 6, t + 1) if d in day_map]
            r7_comp = np.mean([w.quests_completed / max(1, w.quests_assigned) for w in window_7])
            r7_skip = np.mean([w.quests_skipped / max(1, w.quests_assigned) for w in window_7])

            # 14-day window: [t-13, t]
            window_14 = [day_map[d] for d in range(t - 13, t + 1) if d in day_map]
            r14_comp = np.mean([w.quests_completed / max(1, w.quests_assigned) for w in window_14])
            r14_skip = np.mean([w.quests_skipped / max(1, w.quests_assigned) for w in window_14])

            # 3. Current streak and days since completion
            cur_streak = streak_by_day[t]
            # Days since last completion
            days_since_comp = 0
            for back_d in range(t, max(-1, t - 14), -1):
                if back_d in day_map and day_map[back_d].quests_completed > 0:
                    days_since_comp = t - back_d
                    break
            else:
                days_since_comp = 14

            # 4. Context for tomorrow (calendar properties only)
            tomorrow_dow = tomorrow_rec.day_of_week
            dow_sin = float(np.sin(2 * np.pi * tomorrow_dow / 7.0))
            dow_cos = float(np.cos(2 * np.pi * tomorrow_dow / 7.0))
            tomorrow_planned_load = float(tomorrow_rec.est_minutes)

            # 5. Overrun ratio over past 7 days
            total_act_7 = sum(w.actual_minutes for w in window_7)
            total_est_7 = sum(w.est_minutes for w in window_7)
            overrun_ratio = float(total_act_7 / max(1.0, total_est_7))

            # 6. Difficulty mix over past 7 days
            total_quests_7 = sum(w.quests_assigned for w in window_7)
            if total_quests_7 > 0:
                diff_easy = sum(w.easy_count for w in window_7) / total_quests_7
                diff_med = sum(w.med_count for w in window_7) / total_quests_7
                diff_hard = sum(w.hard_count for w in window_7) / total_quests_7
            else:
                diff_easy, diff_med, diff_hard = 0.33, 0.33, 0.34

            # 7. Readiness / TSB as of day t
            readiness_tsb = float(current_rec.tsb)

            # 8. XP velocity (7-day daily mean)
            xp_velocity = float(np.mean([w.xp_earned for w in window_7]))

            # --- TARGETS for Day t+1 ---
            tomorrow_comp_rate = tomorrow_rec.quests_completed / max(1, tomorrow_rec.quests_assigned)
            # Y_miss: completes < 50% of tomorrow's assigned quests
            y_miss = int(tomorrow_comp_rate < 0.5)

            # Y_break: streak ends tomorrow (was >0 at day t, drops to 0 at t+1)
            tomorrow_streak = streak_by_day[tomorrow_day]
            y_break = int(cur_streak > 0 and tomorrow_streak == 0)

            row = {
                "user_id": user_id,
                "as_of_day": t,
                "target_day": tomorrow_day,
                "lag_1_completion_rate": float(lags[0]),
                "lag_2_completion_rate": float(lags[1]),
                "lag_3_completion_rate": float(lags[2]),
                "lag_4_completion_rate": float(lags[3]),
                "lag_5_completion_rate": float(lags[4]),
                "lag_6_completion_rate": float(lags[5]),
                "lag_7_completion_rate": float(lags[6]),
                "rolling_3d_completion_rate": float(r3_comp),
                "rolling_7d_completion_rate": float(r7_comp),
                "rolling_14d_completion_rate": float(r14_comp),
                "rolling_3d_skip_rate": float(r3_skip),
                "rolling_7d_skip_rate": float(r7_skip),
                "rolling_14d_skip_rate": float(r14_skip),
                "current_streak": int(cur_streak),
                "days_since_last_completion": int(days_since_comp),
                "tomorrow_dow_sin": dow_sin,
                "tomorrow_dow_cos": dow_cos,
                "tomorrow_planned_load": tomorrow_planned_load,
                "overrun_ratio": overrun_ratio,
                "difficulty_mix_easy": float(diff_easy),
                "difficulty_mix_medium": float(diff_med),
                "difficulty_mix_hard": float(diff_hard),
                "readiness_tsb": readiness_tsb,
                "xp_velocity": xp_velocity,
                "y_miss": y_miss,
                "y_break": y_break,
            }
            rows.append(row)

    import pandas as pd
    return pd.DataFrame(rows)


def build_realtime_feature_vector(
    recent_daily_records: List[DailyUserRecord],
    tomorrow_dow: int,
    tomorrow_planned_load: float = 30.0,
) -> np.ndarray:
    """
    Extracts a single 1D feature vector for production real-time scoring of tomorrow's risk.
    recent_daily_records must be sorted chronologically ending at today (Day t).
    """
    if not recent_daily_records:
        return np.zeros(len(FEATURE_COLUMNS))

    # Current day is the last record
    today_rec = recent_daily_records[-1]
    t = today_rec.day
    day_map = {r.day: r for r in recent_daily_records}

    # Lags 1..7
    lags = []
    for offset in range(7):
        d = t - offset
        if d in day_map:
            r = day_map[d]
            lags.append(r.quests_completed / max(1, r.quests_assigned))
        else:
            lags.append(0.5)

    # Windows
    w3 = [day_map[d] for d in range(t - 2, t + 1) if d in day_map]
    r3_comp = float(np.mean([w.quests_completed / max(1, w.quests_assigned) for w in w3])) if w3 else 0.5
    r3_skip = float(np.mean([w.quests_skipped / max(1, w.quests_assigned) for w in w3])) if w3 else 0.0

    w7 = [day_map[d] for d in range(t - 6, t + 1) if d in day_map]
    r7_comp = float(np.mean([w.quests_completed / max(1, w.quests_assigned) for w in w7])) if w7 else 0.5
    r7_skip = float(np.mean([w.quests_skipped / max(1, w.quests_assigned) for w in w7])) if w7 else 0.0

    w14 = [day_map[d] for d in range(t - 13, t + 1) if d in day_map]
    r14_comp = float(np.mean([w.quests_completed / max(1, w.quests_assigned) for w in w14])) if w14 else 0.5
    r14_skip = float(np.mean([w.quests_skipped / max(1, w.quests_assigned) for w in w14])) if w14 else 0.0

    # Streak
    streak = 0
    for d in sorted(day_map.keys()):
        r = day_map[d]
        if (r.quests_completed / max(1, r.quests_assigned)) >= 0.5:
            streak += 1
        else:
            streak = 0

    days_since_comp = 0
    for back_d in range(t, max(-1, t - 14), -1):
        if back_d in day_map and day_map[back_d].quests_completed > 0:
            days_since_comp = t - back_d
            break
    else:
        days_since_comp = 14

    dow_sin = float(np.sin(2 * np.pi * tomorrow_dow / 7.0))
    dow_cos = float(np.cos(2 * np.pi * tomorrow_dow / 7.0))

    tot_act_7 = sum(w.actual_minutes for w in w7) if w7 else 30.0
    tot_est_7 = sum(w.est_minutes for w in w7) if w7 else 30.0
    overrun = float(tot_act_7 / max(1.0, tot_est_7))

    tot_q_7 = sum(w.quests_assigned for w in w7) if w7 else 0
    if tot_q_7 > 0:
        d_easy = sum(w.easy_count for w in w7) / tot_q_7
        d_med = sum(w.med_count for w in w7) / tot_q_7
        d_hard = sum(w.hard_count for w in w7) / tot_q_7
    else:
        d_easy, d_med, d_hard = 0.33, 0.33, 0.34

    vec = [
        lags[0],
        lags[1],
        lags[2],
        lags[3],
        lags[4],
        lags[5],
        lags[6],
        r3_comp,
        r7_comp,
        r14_comp,
        r3_skip,
        r7_skip,
        r14_skip,
        float(streak),
        float(days_since_comp),
        dow_sin,
        dow_cos,
        float(tomorrow_planned_load),
        overrun,
        float(d_easy),
        float(d_med),
        float(d_hard),
        float(today_rec.tsb),
        float(np.mean([w.xp_earned for w in w7])) if w7 else 50.0,
    ]
    return np.array(vec, dtype=np.float32)
