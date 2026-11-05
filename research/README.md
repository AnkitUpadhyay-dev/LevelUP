# LevelUP Research: Personalized Adaptive Gamification

This directory contains the academic research architecture, simulation environments, experimental results, and statistical notebooks for the **LevelUP Real-Life Leveling System** 3rd-year research project.

---

## 🔬 Research Hypotheses & Structure

1. **Phase 0: Shared Foundation**
   - Non-blocking telemetry event logging (`quest_events` table).
   - Grounded synthetic user simulator with persona parameterization and autoregressive habit dynamics.
   - Deterministic seed reproduction with 95% non-parametric bootstrap confidence intervals.
2. **Phase 1: Fitness-Fatigue Modeling (`backend/app/research/fatigue/`)**
   - Two-component Banister impulse-response model ($p(t) = p_0 + k_1 \sum w(s)e^{-(t-s)/\tau_1} - k_2 \sum w(s)e^{-(t-s)/\tau_2}$).
   - CTL (42-day EWMA), ATL (7-day EWMA), TSB, and ACWR monitoring.
3. **Phase 2: Contextual-Bandit Quest Assignment (`backend/app/research/bandit/`)**
   - Multi-armed contextual bandit (LinUCB, LinTS, UCB1, Epsilon-Greedy, MABWiser).
   - Safety guardrails (readiness masking, consecutive skip buffers).
   - Off-Policy Evaluation (OPE) with Inverse Propensity Weighting (IPW) and Doubly Robust estimators.
4. **Phase 3: Adherence & Relapse Prediction (`backend/app/research/adherence/`)**
   - Strictly leak-free temporal lag features.
   - Survival analysis (Kaplan-Meier, Cox Proportional Hazards via Lifelines).
   - JITAI risk score and bounded notification intervention loop.
5. **Phase 4: XP-Curve & Gamification Dynamics (`backend/app/research/gamification/`)**
   - Mesa Agent-Based Modeling (ABM) with Self-Determination Theory (competence, autonomy) and Fogg Behavior Model prompts.
   - Global sensitivity analysis with SALib (Sobol / Morris).
6. **Phase 5: Academic Report Scaffold (`research/REPORT.md`)**
   - Full publication-ready report template adhering to scientific standards.

---

## 🗄️ Database Schema: `quest_events`

| Column | Type | Description |
|---|---|---|
| `id` | `Integer PK` | Unique telemetry record ID |
| `user_id_hash` | `String(32)` | Deterministic SHA-256 salted pseudonym |
| `quest_id` | `Integer` | Referenced quest ID (nullable for synthetic data) |
| `quest_type` | `String(50)` | `daily`, `weekly`, `main`, `side`, `boss` |
| `difficulty` | `Integer` | 1 (Sedentary/Low) to 5 (Advanced) |
| `time_slot` | `String(20)` | `morning`, `afternoon`, `evening`, `night` |
| `est_minutes` | `Integer` | Scheduled duration budget |
| `actual_minutes`| `Integer` | Actual completed duration |
| `assigned_at` | `DateTime` | Assignment timestamp |
| `completed_at` | `DateTime` | Completion timestamp |
| `status` | `String(30)` | `assigned`, `completed`, `skipped`, `expired` |
| `policy_name` | `String(50)` | Generating policy (`rule_engine`, `linucb`, `random`) |
| `propensity` | `Float` | Probability policy selected this action ($P(A \mid X)$) |
| `experiment_arm`| `String(50)`| `control` (rule engine) vs `treatment` (bandit) |
| `context_json` | `JSON` | Encoded context vector at decision time |
| `model_version` | `String(50)`| Pinned model version tag |

---

## 🚀 Running Simulations & Research Pipelines

Run benchmark experiment pipelines from workspace root:

```powershell
# Phase 0: Shared Foundation & Baseline Persona Simulation
python -m backend.app.research.run --days 30 --seeds 10 --output-dir research/results

# Phase 1: Fitness-Fatigue Modeling & Bounded Optimization
$env:PYTHONPATH="backend"; .\venv\Scripts\python.exe -m app.research.fatigue.evaluate

# Phase 2: Contextual Bandits & Offline Policy Evaluation (OPE)
$env:PYTHONPATH="backend"; .\venv\Scripts\python.exe -m app.research.bandit.evaluate

# Phase 3: Adherence & Relapse Prediction (JITAI Trial)
$env:PYTHONPATH="backend"; .\venv\Scripts\python.exe -m app.research.adherence.evaluate

# Phase 4: XP-Curve & Gamification Dynamics (Mesa ABM & SALib Sobol)
$env:PYTHONPATH="backend"; .\venv\Scripts\python.exe -m app.research.gamification.evaluate

# Full Backend Pytest Test Suite (32 tests)
.\venv\Scripts\python.exe -m pytest backend/tests/ -v
```

---

## 📊 Reproducible Jupyter Notebooks

- [`01_bandit.ipynb`](file:///c:/Users/ankit/Documents/3YearProjects/LevelUP/research/notebooks/01_bandit.ipynb): LinUCB, LinTS, and Doubly Robust OPE evaluation.
- [`02_adherence.ipynb`](file:///c:/Users/ankit/Documents/3YearProjects/LevelUP/research/notebooks/02_adherence.ipynb): Strict no-leakage verification, calibrated models, and Cox PH survival.
- [`03_gamification.ipynb`](file:///c:/Users/ankit/Documents/3YearProjects/LevelUP/research/notebooks/03_gamification.ipynb): Normalized progression curves, Mesa ABM retention, and Sobol sensitivity.
- [`04_fatigue.ipynb`](file:///c:/Users/ankit/Documents/3YearProjects/LevelUP/research/notebooks/04_fatigue.ipynb): Banister impulse-response, CTL/ATL/TSB monitoring, and bounded optimization.

---

## 📄 Formal Academic Report

The complete formal academic paper is located at:
- **[`research/REPORT.md`](file:///c:/Users/ankit/Documents/3YearProjects/LevelUP/research/REPORT.md)**: Full report covering Abstract, Related Work, RQ1–RQ4, System Architecture, Mathematical Formulations, Empirical Results, Threats to Validity, Physiological Safety/Ethics, Model Training Protocol, and a 2–4 Week Pilot-Study Protocol Template.
