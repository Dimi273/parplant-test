FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    g++ \
    libpq-dev \
    poppler-utils \
    libgomp1 \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

FROM base AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock ./
COPY packages/parlant-platform-common ./packages/parlant-platform-common
COPY services/crm-service ./services/crm-service

# Sync packages except paddlepaddle
RUN uv sync --all-packages --no-install-package paddlepaddle

# Install PaddlePaddle into the uv virtual environment from custom repository
RUN uv pip install --no-cache paddlepaddle==3.2.0 --index-url https://www.paddlepaddle.org.cn/packages/stable/cpu/

FROM base AS development

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock ./
COPY packages/parlant-platform-common ./packages/parlant-platform-common
COPY services/crm-service ./services/crm-service

# Sync packages except paddlepaddle
RUN uv sync --all-packages --no-install-package paddlepaddle

# Install PaddlePaddle into the uv virtual environment from custom repository
RUN uv pip install --no-cache paddlepaddle==3.2.0 --index-url https://www.paddlepaddle.org.cn/packages/stable/cpu/

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/packages/parlant-platform-common/src:/app/services/crm-service/src"

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["uvicorn", "crm_service.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS production

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/packages/parlant-platform-common/src /app/packages/parlant-platform-common/src
COPY --from=builder /app/services/crm-service/src /app/services/crm-service/src

RUN groupadd -r appuser && useradd -r -g appuser appuser && \
    chown -R appuser:appuser /app

USER appuser

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/packages/parlant-platform-common/src:/app/services/crm-service/src"

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["gunicorn", "crm_service.main:app", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120"]
