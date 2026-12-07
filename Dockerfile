# ==============================================================================
# Stage 1: Build React + Vite Frontend SPA
# ==============================================================================
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ==============================================================================
# Stage 2: Python Production Backend & ML Inference Engine (Gunicorn)
# ==============================================================================
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by LightGBM / XGBoost / builds
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend, ML models, migrations, and compiled frontend dist
COPY backend /app/backend
COPY ml /app/ml
COPY migrations /app/migrations
COPY wsgi.py /app/wsgi.py
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

ENV PYTHONPATH=/app
ENV APP_ENV=production
ENV PORT=5001

EXPOSE 5001

CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5001} --workers ${WEB_CONCURRENCY:-1} --threads 4 --timeout 120 wsgi:app"]
