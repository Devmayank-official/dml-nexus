"""Rich table components for structured output."""

from __future__ import annotations

import os
import sys
from typing import Any

from rich import box
from rich.console import Console
from rich.table import Table

from dml_nexus.tui.themes import DML_NEXUS_THEME

# Detect terminal capabilities
IS_WINDOWS = sys.platform == "win32"
IS_WINDOWS_TERMINAL = IS_WINDOWS and os.environ.get("WT_SESSION")
IS_LEGACY_WINDOWS = IS_WINDOWS and not IS_WINDOWS_TERMINAL

# Use legacy mode only for old Windows CMD
console = Console(legacy_windows=IS_LEGACY_WINDOWS)

# Choose box style based on terminal capabilities
if IS_LEGACY_WINDOWS:
    BOX_STYLE = box.ASCII  # ASCII borders for old CMD
    ICON_ACTIVE = "[+]"
    ICON_INACTIVE = "[-]"
else:
    BOX_STYLE = box.ROUNDED  # Unicode rounded borders for modern terminals
    ICON_ACTIVE = "✅"
    ICON_INACTIVE = "❌"


def create_table(
    title: str | None = None,
    columns: list[tuple[str, dict[str, Any]]] | None = None,
    border_style: str = "cyan",
    show_header: bool = True,
    header_style: str = "bold cyan",
) -> Table:
    """Create a styled table.

    Args:
        title: Optional table title.
        columns: List of (column_name, style_dict) tuples.
        border_style: Border color style.
        show_header: Whether to show column headers.
        header_style: Style for header row.

    Returns:
        Rich Table object.
    """
    table = Table(
        title=title,
        show_header=show_header,
        header_style=header_style,
        border_style=border_style,
        box=BOX_STYLE,
        expand=True,
    )

    if columns:
        for col_name, style_dict in columns:
            table.add_column(col_name, **style_dict)

    return table


def create_key_value_table(
    data: dict[str, Any],
    title: str | None = None,
    key_style: str = "bold white",
    value_style: str = "white",
) -> Table:
    """Create a key-value table.

    Args:
        data: Dictionary of key-value pairs.
        title: Optional table title.
        key_style: Style for key column.
        value_style: Style for value column.

    Returns:
        Rich Table object.
    """
    table = Table(
        title=title,
        show_header=False,
        box=BOX_STYLE,
        padding=(0, 2),
    )

    table.add_column("Key", style=key_style, min_width=15)
    table.add_column("Value", style=value_style)

    for key, value in data.items():
        table.add_row(key, str(value))

    return table


def create_task_table(
    tasks: list[dict[str, Any]],
    title: str = "Tasks",
) -> Table:
    """Create a table displaying tasks.

    Args:
        tasks: List of task dictionaries with name, command, status, etc.
        title: Table title.

    Returns:
        Rich Table object.
    """
    table = Table(
        title=title,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        box=BOX_STYLE,
        expand=True,
    )

    table.add_column("Name", style="bold white", min_width=20)
    table.add_column("Command", style="green", min_width=30)
    table.add_column("Status", style="yellow", min_width=12)
    table.add_column("Last Run", style="dim white", min_width=20)

    for task in tasks:
        status_style = {
            "success": "green",
            "failed": "red",
            "pending": "yellow",
            "running": "cyan",
        }.get(task.get("status", "pending"), "white")

        table.add_row(
            task.get("name", "Unknown"),
            task.get("command", "N/A"),
            f"[{status_style}]{task.get('status', 'pending')}[/{status_style}]",
            task.get("last_run", "Never"),
        )

    return table


def create_profile_table(
    profiles: list[dict[str, Any]],
    active_profile: str,
    title: str = "Profiles",
) -> Table:
    """Create a table displaying profiles.

    Args:
        profiles: List of profile dictionaries.
        active_profile: Name of currently active profile.
        title: Table title.

    Returns:
        Rich Table object.
    """
    table = Table(
        title=title,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        box=BOX_STYLE,
        expand=True,
    )

    table.add_column("Name", style="bold white", min_width=20)
    table.add_column("Active", style="green", min_width=10)
    table.add_column("Created", style="dim white", min_width=25)
    table.add_column("Variables", style="yellow", min_width=15)

    for profile in profiles:
        is_active = profile.get("name") == active_profile
        active_marker = ICON_ACTIVE if is_active else ICON_INACTIVE
        active_style = "green" if is_active else "dim"

        table.add_row(
            profile.get("name", "Unknown"),
            f"[{active_style}]{active_marker}[/{active_style}]",
            profile.get("created_at", "Unknown"),
            str(len(profile.get("variables", {}))),
        )

    return table


def create_plugin_table(
    plugins: list[dict[str, Any]],
    title: str = "Plugins",
) -> Table:
    """Create a table displaying plugins.

    Args:
        plugins: List of plugin dictionaries.
        title: Table title.

    Returns:
        Rich Table object.
    """
    table = Table(
        title=title,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        box=BOX_STYLE,
        expand=True,
    )

    table.add_column("Name", style="bold blue", min_width=25)
    table.add_column("Version", style="dim white", min_width=12)
    table.add_column("Status", style="green", min_width=12)
    table.add_column("Description", style="white", min_width=40)

    for plugin in plugins:
        status_style = "green" if plugin.get("enabled", False) else "dim"
        status_text = "Enabled" if plugin.get("enabled", False) else "Disabled"

        table.add_row(
            plugin.get("name", "Unknown"),
            plugin.get("version", "N/A"),
            f"[{status_style}]{status_text}[/{status_style}]",
            plugin.get("description", "No description"),
        )

    return table


def create_workflow_table(
    workflows: list[dict[str, Any]],
    title: str = "Workflows",
) -> Table:
    """Create a table displaying workflows.

    Args:
        workflows: List of workflow dictionaries.
        title: Table title.

    Returns:
        Rich Table object.
    """
    table = Table(
        title=title,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        box=BOX_STYLE,
        expand=True,
    )

    table.add_column("Name", style="bold white", min_width=25)
    table.add_column("Steps", style="yellow", min_width=10)
    table.add_column("Status", style="cyan", min_width=12)
    table.add_column("Last Run", style="dim white", min_width=20)

    for workflow in workflows:
        status_style = {
            "success": "green",
            "failed": "red",
            "pending": "yellow",
            "running": "cyan",
        }.get(workflow.get("status", "pending"), "white")

        table.add_row(
            workflow.get("name", "Unknown"),
            str(workflow.get("steps_count", 0)),
            f"[{status_style}]{workflow.get('status', 'pending')}[/{status_style}]",
            workflow.get("last_run", "Never"),
        )

    return table
