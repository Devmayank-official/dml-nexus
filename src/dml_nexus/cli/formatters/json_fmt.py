"""JSON output formatter."""

from __future__ import annotations

import json
from typing import Any

from rich.console import Console
from rich.json import JSON

from dml_nexus.tui.themes import DML_NEXUS_THEME

console = Console(theme=DML_NEXUS_THEME)


def format_json(
    data: Any,
    indent: int = 2,
    sort_keys: bool = False,
    highlight: bool = True,
) -> str:
    """Format data as JSON string.

    Args:
        data: Data to format.
        indent: JSON indentation level.
        sort_keys: Whether to sort keys alphabetically.
        highlight: Whether to apply syntax highlighting.

    Returns:
        JSON string.
    """
    return json.dumps(data, indent=indent, sort_keys=sort_keys, default=str)


def print_json(
    data: Any,
    indent: int = 2,
    sort_keys: bool = False,
) -> None:
    """Print data as formatted JSON.

    Args:
        data: Data to print.
        indent: JSON indentation level.
        sort_keys: Whether to sort keys alphabetically.
    """
    json_str = format_json(data, indent, sort_keys)
    console.print(JSON(json_str))


def to_json_response(
    data: Any,
    success: bool = True,
    message: str | None = None,
) -> dict[str, Any]:
    """Create a standardized JSON response.

    Args:
        data: Response data.
        success: Whether the operation was successful.
        message: Optional message.

    Returns:
        Standardized response dictionary.
    """
    response = {
        "success": success,
        "data": data,
    }

    if message:
        response["message"] = message

    return response
