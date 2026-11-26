# Stage 1: Build the React frontend
FROM node:24-bookworm-slim AS frontend-builder

WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


# Stage 2: Python application runtime
FROM python:3.13-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app/backend

COPY backend/requirements.txt ./

RUN python -m pip install --no-cache-dir -r requirements.txt

# Copy backend application and tests
COPY backend/app ./app
COPY backend/tests ./tests

# Copy original datasets
COPY data/ /app/data/

# Copy compiled React frontend
COPY --from=frontend-builder \
    /build/frontend/dist /app/frontend/dist

# Run the application as a non-root user
RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid appuser appuser

USER appuser

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]