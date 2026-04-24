"""Cross-platform console utilities."""

from __future__ import annotations

import sys

from rich.console import Console

# Create console with Windows compatibility
console = Console(legacy_windows=True)

# Cross-platform symbols
if sys.platform == "win32":
    # Windows-safe ASCII symbols
    CHECK = "[green][+][/green]"
    CROSS = "[red][-][/red]"
    ARROW = "->"
    BULLET = "*"
else:
    # Unicode symbols for other platforms
    CHECK = "[green]✓[/green]"
    CROSS = "[red]✗[/red]"
    ARROW = "→"
    BULLET = "•"


def success(message: str) -> None:
    """Print success message."""
    console.print(f"{CHECK} {message}")


def error(message: str) -> None:
    """Print error message."""
    console.print(f"{CROSS} {message}")


def warning(message: str) -> None:
    """Print warning message."""
    console.print(f"[yellow]⚠ {message}[/yellow]")


def info(message: str) -> None:
    """Print info message."""
    console.print(f"[blue]ℹ {message}[/blue]")


__all__ = ["console", "CHECK", "CROSS", "ARROW", "BULLET", "success", "error", "warning", "info"]
