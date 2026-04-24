"""Table output formatter."""

from __future__ import annotations

from typing import Any

from rich.console import Console
from rich.table import Table

from dml_nexus.tui.tables import create_table
from dml_nexus.tui.themes import DML_NEXUS_THEME

console = Console(theme=DML_NEXUS_THEME)


def format_table(
    data: list[dict[str, Any]],
    columns: list[str] | None = None,
    title: str | None = None,
) -> Table:
    """Format data as a Rich table.

    Args:
        data: List of dictionaries with same keys.
        columns: Optional list of column names to display.
        title: Optional table title.

    Returns:
        Rich Table object.
    """
    if not data:
        return create_table(title=title or "No Data")

    # Auto-detect columns if not specified
    if columns is None:
        columns = list(data[0].keys())

    table = create_table(title=title)

    # Add columns
    for col in columns:
        table.add_column(col.capitalize(), style="white")

    # Add rows
    for row in data:
        table.add_row(*[str(row.get(col, "N/A")) for col in columns])

    return table


def print_table(
    data: list[dict[str, Any]],
    columns: list[str] | None = None,
    title: str | None = None,
) -> None:
    """Print data as a formatted table.

    Args:
        data: List of dictionaries.
        columns: Optional column names.
        title: Optional title.
    """
    table = format_table(data, columns, title)
    console.print(table)


def format_list(
    items: list[Any],
    title: str | None = None,
    numbered: bool = False,
) -> str:
    """Format a list for display.

    Args:
        items: List of items to format.
        title: Optional title.
        numbered: Whether to number items.

    Returns:
        Formatted list string.
    """
    if not items:
        return "No items"

    lines = []
    if title:
        lines.append(f"\n[bold]{title}[/]:")

    for i, item in enumerate(items, 1):
        if numbered:
            lines.append(f"  {i}. {item}")
        else:
            lines.append(f"  • {item}")

    return "\n".join(lines)
