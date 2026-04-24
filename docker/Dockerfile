FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

LABEL org.opencontainers.image.title="DML Nexus: High-Performance Workflow Orchestration Engine"
LABEL org.opencontainers.image.description="Distributed-grade high-performance workflow orchestration engine"
LABEL org.opencontainers.image.vendor="DML Labs"
LABEL org.opencontainers.image.licenses="Apache-2.0"

WORKDIR /app

FROM base AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src/ src/

RUN pip install build && python -m build --wheel

FROM base AS production

RUN useradd --create-home --shell /bin/bash --uid 1000 appuser

COPY --from=builder /app/dist/*.whl /tmp/
RUN pip install /tmp/*.whl && rm /tmp/*.whl

VOLUME ["/home/appuser/DML Labs/DML Nexus/config"]
VOLUME ["/home/appuser/DML Labs/DML Nexus/data"]
VOLUME ["/home/appuser/DML Labs/DML Nexus/logs"]

USER appuser
WORKDIR /home/appuser

ENTRYPOINT ["dml-nexus"]
CMD ["--help"]

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD dml-nexus system doctor --exit-code || exit 1

FROM base AS development

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    vim \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src/ src/
COPY tests/ tests/
COPY docs/ docs/

RUN pip install -e ".[dev,docs]"

RUN pre-commit install

WORKDIR /app

CMD ["bash"]

FROM python:3.11-alpine AS minimal

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

LABEL org.opencontainers.image.title="DML Nexus (Minimal)"
LABEL org.opencontainers.image.description="Minimal Alpine build of DML Nexus"

WORKDIR /app

COPY --from=builder /app/dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl

ENTRYPOINT ["dml-nexus"]
CMD ["--help"]
