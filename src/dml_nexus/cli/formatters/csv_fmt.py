"""CSV output formatter."""

from __future__ import annotations

import csv
import io
from typing import Any

from rich.console import Console

from dml_nexus.tui.themes import DML_NEXUS_THEME

console = Console(theme=DML_NEXUS_THEME)


def format_csv(
    data: list[dict[str, Any]],
    delimiter: str = ",",
    include_header: bool = True,
) -> str:
    """Format data as CSV string.

    Args:
        data: List of dictionaries with same keys.
        delimiter: CSV delimiter character.
        include_header: Whether to include header row.

    Returns:
        CSV string.
    """
    if not data:
        return ""

    # Auto-detect fieldnames from first row
    fieldnames = list(data[0].keys())

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
        delimiter=delimiter,
    )

    if include_header:
        writer.writeheader()

    writer.writerows(data)

    return output.getvalue()


def print_csv(
    data: list[dict[str, Any]],
    delimiter: str = ",",
    include_header: bool = True,
) -> None:
    """Print data as CSV.

    Args:
        data: List of dictionaries.
        delimiter: CSV delimiter character.
        include_header: Whether to include header row.
    """
    csv_str = format_csv(data, delimiter, include_header)
    console.print(csv_str, markup=False, highlight=False)


def format_csvl(
    data: list[dict[str, Any]],
    delimiter: str = ",",
) -> str:
    """Format data as CSV Lines (one JSON object per line with CSV-like structure).

    Args:
        data: List of dictionaries.
        delimiter: Delimiter for values.

    Returns:
        CSVL string (one line per record).
    """
    if not data:
        return ""

    lines = []
    fieldnames = list(data[0].keys())

    for row in data:
        values = [str(row.get(field, "")) for field in fieldnames]
        lines.append(delimiter.join(values))

    return "\n".join(lines)
