# LevelUP — Capacitor Android Build Guide

## Prerequisites
- Node.js 18+
- Android Studio (with Android SDK)
- Java 17+

## First-Time Setup (already done)
```
npm install
npx cap add android      # already in repo
```

## Daily Workflow

### 1. Dev (web browser)
```bash
npm run dev
```
Open http://localhost:5173 in browser.

### 2. Build + Sync to Android
```bash
npm run cap:sync
```
This runs: `npm run build` → `npx cap sync android`

### 3. Open in Android Studio
```bash
npx cap open android
```
Then press ▶ Run in Android Studio to deploy to emulator/device.

### 4. One-liner (build + sync + open Android Studio)
```bash
npm run cap:android
```

---

## Production Build (Render backend)
1. Edit `.env.production` and set your actual Render URL:
   ```
   VITE_API_URL=https://YOUR_APP.onrender.com/api
   ```
2. Run:
   ```bash
   npm run cap:android
   ```
3. In Android Studio → Build → Generate Signed APK / Bundle

---

## Project Structure
```
frontend/
├── android/               ← Capacitor Android project (open in Android Studio)
├── src/                   ← React/TypeScript source
├── dist/                  ← Built web assets (auto-generated)
├── capacitor.config.ts    ← Capacitor configuration
├── .env.development       ← Dev env (proxies to localhost:8000)
├── .env.production        ← Production env (set your Render URL here)
└── vite.config.ts         ← Vite + PWA config
```

## App IDs
- Android: `com.levelup.app`
- App name: `LevelUP`