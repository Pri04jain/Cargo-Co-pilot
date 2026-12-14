#!/bin/bash
set -e

echo "=== Cargo Copilot startup ==="
echo "DATABASE_URL prefix: ${DATABASE_URL:0:30}..."
echo "REDIS_URL prefix: ${REDIS_URL:0:20}..."
echo "PORT: $PORT"

echo "=== Running Alembic migrations ==="
alembic upgrade head

echo "=== Starting API server ==="
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
