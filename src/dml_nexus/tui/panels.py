"""Rich panel components for output."""

from __future__ import annotations

import os
import sys
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from dml_nexus.tui.themes import DML_NEXUS_THEME

# Detect terminal capabilities
IS_WINDOWS = sys.platform == "win32"
IS_WINDOWS_TERMINAL = IS_WINDOWS and os.environ.get("WT_SESSION")
IS_LEGACY_WINDOWS = IS_WINDOWS and not IS_WINDOWS_TERMINAL

# Use legacy mode only for old Windows CMD
console = Console(legacy_windows=IS_LEGACY_WINDOWS)

# Cross-platform icons
if IS_LEGACY_WINDOWS:
    # Old Windows CMD - ASCII only
    ICONS = {
        "success": "[+]",
        "error": "[-]",
        "warning": "[!]",
        "info": "[i]",
        "thinking": "[?]",
        "running": "[~]",
    }
else:
    # Modern terminals (Windows Terminal, macOS, Linux) - Unicode
    ICONS = {
        "success": "✅",
        "error": "❌",
        "warning": "⚠️",
        "info": "ℹ️",
        "thinking": "🤔",
        "running": "🔄",
    }


def create_status_panel(
    title: str,
    message: str,
    status: str = "info",
    border_style: str = "cyan",
) -> Panel:
    """Create a status panel with icon and styling.

    Args:
        title: Panel title.
        message: Main message content.
        status: Status type (success, error, warning, info).
        border_style: Border color style.

    Returns:
        Rich Panel object.
    """
    icon = ICONS.get(status, "•")
    content = Text(f"{icon} {message}", style=status)

    return Panel(
        content,
        title=f"[bold]{title}[/]",
        border_style=border_style,
        padding=(1, 2),
    )


def create_info_panel(
    title: str,
    content: RenderableType | str,
    border_style: str = "cyan",
) -> Panel:
    """Create an informational panel.

    Args:
        title: Panel title.
        content: Panel content (text or renderable).
        border_style: Border color style.

    Returns:
        Rich Panel object.
    """
    return Panel(
        content,
        title=f"[bold]{title}[/]",
        border_style=border_style,
        padding=(1, 2),
    )


def create_error_panel(
    title: str,
    error_message: str,
    details: dict[str, Any] | None = None,
) -> Panel:
    """Create an error panel with optional details.

    Args:
        title: Error title.
        error_message: Main error message.
        details: Optional additional error details.

    Returns:
        Rich Panel object.
    """
    content = Text(f"{ICONS['error']} {error_message}", style="error")

    if details:
        from rich.table import Table

        table = Table(show_header=False, box=None, padding=(0, 1))
        table.add_column("Key", style="keyword")
        table.add_column("Value", style="string")

        for key, value in details.items():
            table.add_row(key, str(value))

        from rich.columns import Columns
        content = Columns([content, table])

    return Panel(
        content,
        title=f"[bold error]{title}[/]",
        border_style="red",
        padding=(1, 2),
    )


def create_help_panel(
    title: str,
    description: str,
    usage: str | None = None,
    examples: list[str] | None = None,
) -> Panel:
    """Create a help panel with usage and examples.

    Args:
        title: Help title.
        description: Command description.
        usage: Usage string.
        examples: List of example commands.

    Returns:
        Rich Panel object.
    """
    from rich.markdown import Markdown

    content_parts = [Text(description)]

    if usage:
        content_parts.append(Text("\n", style=""))
        content_parts.append(Text("Usage:\n", style="bold"))
        content_parts.append(Text(usage, style="string"))

    if examples:
        content_parts.append(Text("\n\n", style=""))
        content_parts.append(Text("Examples:\n", style="bold"))
        for example in examples:
            content_parts.append(Text(f"  {example}\n", style="muted"))

    markdown_content = "\n".join(str(part) for part in content_parts)

    return Panel(
        Markdown(markdown_content),
        title=f"[bold]{title}[/]",
        border_style="panel.border",
        padding=(1, 2),
    )
