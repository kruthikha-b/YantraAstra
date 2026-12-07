# YantraAstra

> **"Predict. Explain. Act in Time."**
> Time-Aware Adaptive Predictive Maintenance System built with Flask, LightGBM/XGBoost/TreeSHAP, React, TypeScript, and Tailwind CSS.

## Local Development

### 1. Backend API
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m backend.app
```
Backend runs on `http://localhost:5001` (`/api/v1`).

### 2. Frontend (Vite)
```bash
cd frontend
npm install
npm run dev
```
Frontend runs on `http://localhost:5173`.

## Production Deployment (Single Full-Stack Container)

The multi-stage [Dockerfile](Dockerfile) compiles the React frontend (`frontend/dist`) and serves both the SPA and `/api/v1` REST + ML inference API via **Gunicorn** (`wsgi:app`).

### Option A: Render (Blueprint)
1. Push this repository to GitHub (`main`).
2. In Render Dashboard, select **New -> Blueprint** and connect `kruthikha-b/YantraAstra`.
3. Render reads [`render.yaml`](render.yaml), provisions a managed PostgreSQL database (`yantraastra-db`), builds the Docker image, and starts Gunicorn on `$PORT`.

### Option B: Railway / Fly.io
1. Connect the GitHub repository (`kruthikha-b/YantraAstra`).
2. Railway / Fly.io auto-detects [`Dockerfile`](Dockerfile) and [`Procfile`](Procfile).
3. Set `APP_ENV=production`, `SECRET_KEY`, `JWT_SECRET_KEY`, and optionally `DATABASE_URL` (PostgreSQL; defaults to local SQLite if omitted).

### Option C: Local Docker Compose (Flask + PostgreSQL)
```bash
docker compose up --build
```
App runs on `http://localhost:5001/`.
