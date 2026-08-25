# LEVELUP — Real-Life Leveling System

LEVELUP transforms daily productivity, fitness, learning, hobbies, and habits into a progression-based RPG. Featuring a constraint-based scheduling engine, adaptive progression mechanics (XP, 8 attributes, levels, ranks E→SSS, streaks), interactive focus timers, habit heatmaps, intelligent fitness quest calibration, and a Google Gemini AI System Coach.

---

## ⚡ Quick Start Guide (Local Development)

### 1. Backend (FastAPI + Async SQLAlchemy + Google Gemini)

```bash
# Navigate to project root
cd LevelUP

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Start the FastAPI server (runs on port 8000 with auto-reload)
.\venv\Scripts\uvicorn.exe backend.app.main:app --reload --port 8000
```
- **API Docs & Swagger UI**: `http://127.0.0.1:8000/docs`
- **Health Check**: `http://127.0.0.1:8000/health`

### 2. Frontend (React + TypeScript + Vite + PWA)

```bash
cd frontend

# Run development server
npm run dev
```
- **Web App**: `http://localhost:5173`
- **PWA Install**: Click the glowing **"Install App"** button in the top navbar or the install icon in Chrome/Edge address bar to install as a standalone desktop/mobile app.

---

## 🤖 Google Gemini AI Coach

The AI System Operator is powered natively by Google's **Gemini 2.5 Flash** model via the official `google-genai` SDK:
- Injects rich real-time player context: Level, Rank, 8 attributes, active goals, streaks, today's quests, and habits.
- Delivers tactical, motivating RPG coaching with structured time-blocked quest recommendations.
- Automatically falls back to the built-in intelligent rule engine if offline.

---

## 💪 Intelligent Fitness Engine & Gym Detection

- **Gym Goer Detection**: If the user has `gym`, `weightlifting`, `powerlifting`, or `bodybuilding` in their hobbies/goals, the engine **omits generic unsolicited physical quests**. It recognizes that the user manages their own gym schedule and instead focuses daily quests exclusively on **non-physical goals & hobbies** (GATE preparation, technical learning, coding, music/guitar, reading, language, chess).
- **Realistic Progressive Plans for Non-Gym Users**: No naive 100 pushups or 10km runs. Generates structured, joint-safe progressive prescriptions based on calibrated fitness level (`sedentary`, `beginner`, `intermediate`, `advanced`) with exact warmup, sets, reps, holds, and cooldown steps attached to the quest notes.

---

## 🚀 Render Deployment Architecture (PostgreSQL + Web Service)

The backend is fully configured for deployment on [Render](https://render.com) using the included `backend/render.yaml` Blueprint:

1. Push this repository to your GitHub.
2. In the **Render Dashboard**, click **New → Blueprint** and connect your repository.
3. Render will automatically:
   - Provision a **PostgreSQL database** (`levelup-postgres`).
   - Create a Python **Web Service** running `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   - Wire the PostgreSQL connection string automatically via `DATABASE_URL` (with `asyncpg` async driver).
   - Set environment variables (`GEMINI_API_KEY`, `GEMINI_MODEL=gemini-2.5-flash`, `SECRET_KEY`).

---

## 📱 PWA & Web App Constructor Ready

The frontend is packaged with `vite-plugin-pwa` and Workbox:
- **Standalone App Mode**: Opens in its own window without browser toolbars.
- **Offline Precaching**: Caches static assets for instant load times.
- **Motivational Insignia**: Cyberpunk hunter crest icons in 192x192 and 512x512 with gold/cyan/purple mana crystal motif.
- **Constructor / Web App Wrapper**: Compatible with PWA builder / web app constructors to wrap into an APK (Android) or IPA (iOS).

---

## 🧪 Running Automated Tests

```bash
# Run pytest test suite (covers progression formulas, scheduling, fitness engine, and API routes)
.\venv\Scripts\pytest.exe backend\tests
```

```bash
# Run TypeScript compilation and frontend PWA production build
cd frontend
npm run build
```
