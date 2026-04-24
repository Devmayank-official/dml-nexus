"""Format-related constants."""

from __future__ import annotations

# Supported workflow formats
WORKFLOW_FORMATS: tuple[str, ...] = ("yaml", "json")

# Supported output formats
OUTPUT_FORMATS: tuple[str, ...] = ("table", "json", "jsonl", "csv", "plain")

# Table styling
TABLE_HEADER_STYLE: str = "bold cyan"
TABLE_BORDER_STYLE: str = "dim"
TABLE_BOX_STYLE: str = "ROUNDED"

# Color themes
COLOR_SUCCESS: str = "bold green"
COLOR_ERROR: str = "bold red"
COLOR_WARNING: str = "bold yellow"
COLOR_INFO: str = "bold cyan"
COLOR_MUTED: str = "dim white"
COLOR_ACCENT: str = "bold blue"

# Date/time formats
DATETIME_FORMAT: str = "%Y-%m-%d %H:%M:%S"
ISO_FORMAT: str = "%Y-%m-%dT%H:%M:%S.%fZ"

# File extensions
EXTENSION_YAML: str = ".yaml"
EXTENSION_YML: str = ".yml"
EXTENSION_JSON: str = ".json"
