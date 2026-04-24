"""Plain text output formatter."""

from __future__ import annotations

from typing import Any

from rich.console import Console

from dml_nexus.tui.themes import DML_NEXUS_THEME

console = Console(theme=DML_NEXUS_THEME, force_terminal=False)


def format_plain(
    data: Any,
    separator: str = "\n",
) -> str:
    """Format data as plain text.

    Args:
        data: Data to format.
        separator: Separator between items.

    Returns:
        Plain text string.
    """
    if isinstance(data, list):
        return separator.join(str(item) for item in data)
    elif isinstance(data, dict):
        return separator.join(f"{k}={v}" for k, v in data.items())
    else:
        return str(data)


def print_plain(
    data: Any,
    separator: str = "\n",
) -> None:
    """Print data as plain text.

    Args:
        data: Data to print.
        separator: Separator between items.
    """
    output = format_plain(data, separator)
    console.print(output, markup=False, highlight=False)


def format_key_value(
    data: dict[str, Any],
    separator: str = ": ",
    line_separator: str = "\n",
) -> str:
    """Format dictionary as key-value pairs.

    Args:
        data: Dictionary to format.
        separator: Separator between key and value.
        line_separator: Separator between lines.

    Returns:
        Formatted key-value string.
    """
    lines = []
    for key, value in data.items():
        lines.append(f"{key}{separator}{value}")
    return line_separator.join(lines)
