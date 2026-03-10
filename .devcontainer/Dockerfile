# DML Nexus Development Container
# See: https://containers.dev

FROM mcr.microsoft.com/devcontainers/python:3.11

# Install system dependencies
RUN apt-get update && export DEBIAN_FRONTEND=noninteractive \
    && apt-get -y install --no-install-recommends \
        build-essential \
        git \
        vim \
        curl \
        less \
        jq \
    && apt-get clean -y && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /workspace

# Install Python dependencies
COPY pyproject.toml README.md ./
COPY src/ src/
RUN pip install -e ".[dev,docs]"

# Install pre-commit hooks
RUN pre-commit install

# Set default shell to bash
SHELL ["/bin/bash", "-c"]

# Configure environment
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import dml_nexus; print('OK')" || exit 1

# Default command
CMD ["bash"]
