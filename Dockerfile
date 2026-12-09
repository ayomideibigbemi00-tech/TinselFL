# Tinsel API container (FastAPI + Uvicorn). Used for hosting on Fly.io; any
# container host with a persistent volume mounted at /app/data works the same.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first so code changes don't reinstall them.
COPY pyproject.toml ./
COPY src ./src
RUN python -m pip install ".[api]"

COPY apps/api ./apps/api
COPY curricula ./curricula
COPY deploy/start.sh ./deploy/start.sh

# Institution databases and the directory live in /app/data (relative path
# "data/"), which must be a persistent volume: the container's own disk is
# wiped on every deploy. Fly mounts volumes owned by root, so the process runs
# as the container's root user, isolated inside its own machine.
RUN mkdir -p /app/data

EXPOSE 8000
CMD ["sh", "deploy/start.sh"]
