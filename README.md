# AETHERIA OS

AI-Native, Cross-Platform Nutrition, Training & Cognitive Bio-Fuel SaaS built on the **Obsidian Telemetry** design system.

## Architecture (One Core, All Platforms)
- **`apps/web`** — Next.js App Router (TypeScript) + Tailwind CSS + Framer Motion + Lucide + PWA + IndexedDB local-first engine + on-device `@mediapipe/tasks-vision` PoseLandmarker.
- **`apps/mobile`** — CapacitorJS native bridge (iOS & Android) with Camera, Haptics, Speech, `@capgo/capacitor-health` (Apple HealthKit + Google Health Connect), and `@revenuecat/purchases-capacitor`.
- **`apps/desktop`** — Tauri v2 native bridge (Windows & macOS) with global quick-log hotkey (`Cmd/Ctrl + Shift + L`) and system tray fuel/rest-timer readout.
- **`apps/api`** — Python FastAPI (REST + WebSockets) + PostgreSQL + SQLModel + Alembic + Reverse Trial Entitlements middleware + Modular AI Router + Hybrid Billing Layer (`mock`, Web MoR, RevenueCat).
- **`packages/shared-types`** — Shared TypeScript domain contracts.

## Push to Your GitHub Repository
This archive includes a pre-initialized `.git` repository with clean phase commits on `main`:

```bash
unzip aetheria-os.zip
cd aetheria-os
git remote add origin https://github.com/<YOUR_USERNAME>/aetheria-os.git
git push -u origin main
```

## Quick Start (Local Development)

### 1. Start PostgreSQL + FastAPI Backend
```bash
cp .env.example .env
docker compose up -d postgres
cd apps/api
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
*(Or set `DATABASE_URL=sqlite+aiosqlite:///./aetheria_dev.db` for zero-Docker local testing.)*

### 2. Start Next.js Web App
```bash
pnpm install
pnpm dev:web
```
Open `http://localhost:3000` and click **Load 14-Day Demo Workspace** in the top bar (or open the **Dev Billing Simulator** drawer) to test all Reverse Trial states, 12-Micronutrient Radar, Obsidian Muscle Map, Pose Form Tracker, and AI Command Bar.

### 3. Build Mobile (Capacitor) & Desktop (Tauri)
```bash
# iOS & Android
pnpm mobile:sync

# Windows & macOS
pnpm desktop:dev
```
