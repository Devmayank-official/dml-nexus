"""Application-level constants."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Application metadata
APP_NAME: str = "dml-nexus"
APP_DISPLAY_NAME: str = "DML Nexus: High-Performance Workflow Orchestration Engine"
VERSION: str = "0.1.0"
DESCRIPTION: str = "A distributed-grade automation platform engineered for high-concurrency environments. Featuring a multi-tier (L1/L2/L3) caching architecture, topological dependency resolution, and parallel execution logic, it provides a deterministic foundation for mission-critical DevOps pipelines where latency and reliability are non-negotiable."
AUTHOR: str = "DML Labs"
CREDIT: str = "Developed by DML Labs"
LEAD_ENGINEER: str = "devmayank-official"
LEAD_ENGINEER_GITHUB: str = "https://github.com/devmayank-official"
REPOSITORY_URL: str = "https://github.com/Devmayank-official/dml-nexus"
CONTACT_EMAIL: str = "devmayank.inbox@gmail.com"

# =============================================================================
# SINGLE SOURCE OF TRUTH - BASE PATH
# =============================================================================
# Custom base path for all DML Nexus data (cross-platform)
# =============================================================================

def _get_base_path() -> Path:
    """Get the base path for DML Nexus data storage.
    
    Uses custom path structure: ~/DML Labs/DML Nexus/
    
    Returns:
        Path: Base directory path
    """
    home = Path.home()
    
    if sys.platform == "win32":
        # Windows: C:\Users\%USERNAME%\DML Labs\DML Nexus\
        base = home / "DML Labs" / "DML Nexus"
    elif sys.platform == "darwin":
        # macOS: /Users/%USERNAME%/DML Labs/DML Nexus/
        base = home / "DML Labs" / "DML Nexus"
    else:
        # Linux: /home/%USERNAME%/DML Labs/DML Nexus/
        base = home / "DML Labs" / "DML Nexus"
    
    return base


# Base directory for all DML Nexus data
BASE_DIR: Path = _get_base_path()

# Subdirectories
CONFIG_DIR: Path = BASE_DIR / "config"
DATA_DIR: Path = BASE_DIR / "data"
LOG_DIR: Path = BASE_DIR / "logs"
CACHE_DIR: Path = BASE_DIR / "cache"

# Ensure directories exist
for directory in [BASE_DIR, CONFIG_DIR, DATA_DIR, LOG_DIR, CACHE_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Exit codes
EXIT_SUCCESS: int = 0
EXIT_ERROR: int = 1
EXIT_CONFIG_ERROR: int = 2
EXIT_RUNTIME_ERROR: int = 3
EXIT_INTERRUPTED: int = 130  # Ctrl+C

# File names
CONFIG_FILE: str = "config.json"
DATABASE_FILE: str = "dml_nexus.db"
LOCK_FILE: str = "dml_nexus.lock"
LOG_FILE: str = "dml_nexus.log"
WORKFLOW_EXT: str = ".yaml"

# Environment variables
ENV_PREFIX: str = "DML_NEXUS_"
ENV_CONFIG_FILE: str = f"{ENV_PREFIX}CONFIG"
ENV_DEBUG: str = f"{ENV_PREFIX}DEBUG"
ENV_PROFILE: str = f"{ENV_PREFIX}PROFILE"
ENV_ENCRYPTION_KEY: str = f"{ENV_PREFIX}ENCRYPTION_KEY"

# Defaults
DEFAULT_PROFILE: str = "default"
DEFAULT_TIMEOUT: int = 30  # seconds
DEFAULT_RETRIES: int = 3
DEFAULT_PARALLEL_TASKS: int = 4
DEFAULT_OUTPUT_FORMAT: str = "table"

# Output formats
OUTPUT_FORMATS: tuple[str, ...] = ("table", "json", "jsonl", "csv", "plain")

# Plugin entry point group
PLUGIN_ENTRY_POINT: str = f"{APP_NAME}.plugins"

# AI Route endpoints (mock)
AI_ROUTE_ENDPOINTS: tuple[str, ...] = ("optimize", "refactor", "audit", "security")

# Workflow states
WORKFLOW_STATES: tuple[str, ...] = (
    "pending",
    "queued",
    "running",
    "paused",
    "completed",
    "failed",
    "cancelled",
)

# Task states
TASK_STATES: tuple[str, ...] = (
    "pending",
    "running",
    "completed",
    "failed",
    "skipped",
    "retrying",
)
