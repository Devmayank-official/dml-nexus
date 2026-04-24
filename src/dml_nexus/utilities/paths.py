"""Path utilities for DML Nexus.

Provides easy access to all DML Nexus directories and files.
"""

from __future__ import annotations

import os
from pathlib import Path


def get_home_dir() -> Path:
    """Get user home directory.

    Returns:
        Home directory path.
    """
    return Path.home()


def get_base_dir() -> Path:
    """Get DML Nexus base directory.

    Returns:
        Base directory path.

    Examples:
        Windows: C:\\Users\\%USERNAME%\\DML Labs\\DML Nexus\\
        macOS:   /Users/%USERNAME%/DML Labs/DML Nexus/
        Linux:   /home/%USERNAME%/DML Labs/DML Nexus/
    """
    # Environment variable override
    env_base = os.getenv("DML_NEXUS_BASE_DIR")
    if env_base:
        return Path(env_base)

    # Default: ~/DML Labs/DML Nexus/
    home = get_home_dir()
    return home / "DML Labs" / "DML Nexus"


def get_config_dir() -> Path:
    """Get configuration directory.

    Returns:
        Config directory path (<BASE>/config/).
    """
    env_config = os.getenv("DML_NEXUS_CONFIG_DIR")
    if env_config:
        return Path(env_config)
    return get_base_dir() / "config"


def get_data_dir() -> Path:
    """Get data directory.

    Returns:
        Data directory path (<BASE>/data/).
    """
    env_data = os.getenv("DML_NEXUS_DATA_DIR")
    if env_data:
        return Path(env_data)
    return get_base_dir() / "data"


def get_logs_dir() -> Path:
    """Get logs directory.

    Returns:
        Logs directory path (<BASE>/logs/).
    """
    env_log = os.getenv("DML_NEXUS_LOG_DIR")
    if env_log:
        return Path(env_log)
    return get_base_dir() / "logs"


def get_cache_dir() -> Path:
    """Get cache directory.

    Returns:
        Cache directory path (<BASE>/cache/).
    """
    return get_base_dir() / "cache"


def get_database_path() -> Path:
    """Get SQLite database file path.

    Returns:
        Database file path (<BASE>/data/dml_nexus.db).
    """
    return get_data_dir() / "dml_nexus.db"


def get_config_file_path() -> Path:
    """Get main configuration file path.

    Returns:
        Config file path (<BASE>/config/config.json).
    """
    return get_config_dir() / "config.json"


def get_encryption_key_path() -> Path:
    """Get encryption key file path.

    Returns:
        Encryption key path (<BASE>/config/.encryption_key).
    """
    return get_config_dir() / ".encryption_key"


def get_workflows_dir() -> Path:
    """Get workflows directory.

    Returns:
        Workflows directory path (<BASE>/data/workflows/).
    """
    return get_data_dir() / "workflows"


def get_plugins_dir() -> Path:
    """Get plugins directory.

    Returns:
        Plugins directory path (<BASE>/data/plugins/).
    """
    return get_data_dir() / "plugins"


def get_profiles_dir() -> Path:
    """Get profiles directory.

    Returns:
        Profiles directory path (<BASE>/data/profiles/).
    """
    return get_data_dir() / "profiles"


def get_log_file_path() -> Path:
    """Get main log file path.

    Returns:
        Log file path (<BASE>/logs/dml_nexus.log).
    """
    return get_logs_dir() / "dml_nexus.log"


def get_audit_log_path() -> Path:
    """Get audit log file path.

    Returns:
        Audit log path (<BASE>/logs/audit.log).
    """
    return get_logs_dir() / "audit.log"


def get_metrics_log_path() -> Path:
    """Get metrics log file path.

    Returns:
        Metrics log path (<BASE>/logs/metrics.log).
    """
    return get_logs_dir() / "metrics.log"


def ensure_all_dirs() -> None:
    """Ensure all DML Nexus directories exist."""
    dirs = [
        get_base_dir(),
        get_config_dir(),
        get_data_dir(),
        get_logs_dir(),
        get_cache_dir(),
        get_workflows_dir(),
        get_plugins_dir(),
        get_profiles_dir(),
    ]

    for dir_path in dirs:
        dir_path.mkdir(parents=True, exist_ok=True)


def print_path_summary() -> None:
    """Print summary of all DML Nexus paths."""
    print("\n" + "=" * 60)
    print("  DML Nexus: High-Performance Workflow Orchestration Engine - Path Summary")
    print("=" * 60)
    print(f"\n  Base Directory:     {get_base_dir()}")
    print(f"\n  Directories:")
    print(f"    ├─ Config:        {get_config_dir()}")
    print(f"    ├─ Data:          {get_data_dir()}")
    print(f"    ├─ Logs:          {get_logs_dir()}")
    print(f"    ├─ Cache:         {get_cache_dir()}")
    print(f"    ├─ Workflows:     {get_workflows_dir()}")
    print(f"    ├─ Plugins:       {get_plugins_dir()}")
    print(f"    └─ Profiles:      {get_profiles_dir()}")
    print(f"\n  Files:")
    print(f"    ├─ Config:        {get_config_file_path()}")
    print(f"    ├─ Database:      {get_database_path()}")
    print(f"    ├─ Log:           {get_log_file_path()}")
    print(f"    ├─ Encryption:    {get_encryption_key_path()}")
    print(f"    └─ Audit Log:     {get_audit_log_path()}")
    print("\n" + "=" * 60)


__all__ = [
    "get_base_dir",
    "get_config_dir",
    "get_data_dir",
    "get_logs_dir",
    "get_cache_dir",
    "get_database_path",
    "get_config_file_path",
    "get_encryption_key_path",
    "get_workflows_dir",
    "get_plugins_dir",
    "get_profiles_dir",
    "get_log_file_path",
    "get_audit_log_path",
    "get_metrics_log_path",
    "ensure_all_dirs",
    "print_path_summary",
]
