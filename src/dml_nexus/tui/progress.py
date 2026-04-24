"""Rich progress indicators."""

from __future__ import annotations

import os
import sys
from typing import Any

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

from dml_nexus.tui.themes import DML_NEXUS_THEME

# Detect terminal capabilities
IS_WINDOWS = sys.platform == "win32"
IS_WINDOWS_TERMINAL = IS_WINDOWS and os.environ.get("WT_SESSION")
IS_LEGACY_WINDOWS = IS_WINDOWS and not IS_WINDOWS_TERMINAL

# Use legacy mode only for old Windows CMD
console = Console(legacy_windows=IS_LEGACY_WINDOWS)

# Choose spinner based on terminal capabilities
SPINNER_NAME = "dots" if not IS_LEGACY_WINDOWS else "line"


def create_progress(
    description: str = "Processing...",
    show_time_remaining: bool = True,
    show_time_elapsed: bool = True,
    transient: bool = False,
) -> Progress:
    """Create a progress bar with spinner.

    Args:
        description: Description text for the progress.
        show_time_remaining: Whether to show estimated time remaining.
        show_time_elapsed: Whether to show elapsed time.
        transient: Whether to clear progress on completion.

    Returns:
        Rich Progress object.
    """
    columns: list = [
        SpinnerColumn(spinner_name=SPINNER_NAME, style="progress.spinner"),
        TextColumn("[progress.description]{task.description}", style="progress.description"),
        BarColumn(bar_width=40, style="progress.bar"),
        TaskProgressColumn(),
        MofNCompleteColumn(),
    ]

    if show_time_elapsed:
        columns.append(TimeElapsedColumn())

    if show_time_remaining:
        columns.append(TimeRemainingColumn())

    return Progress(
        *columns,
        console=console,
        transient=transient,
    )


def create_spinner(
    description: str = "Loading...",
    style: str = "progress.spinner",
) -> ProgressContext:
    """Create a simple spinner for unknown-duration operations.

    Args:
        description: Description text for the spinner.
        style: Spinner style.

    Returns:
        ProgressContext object with spinner only.
    """
    return ProgressContext(
        description=description,
        total=None,
        show_bar=False,
        show_spinner=True,
    )


class ProgressContext:
    """Context manager for progress operations."""

    def __init__(
        self,
        description: str = "Processing...",
        total: float | None = 100,
        show_bar: bool = True,
        show_spinner: bool = True,
    ) -> None:
        """Initialize progress context.

        Args:
            description: Description text.
            total: Total units for progress bar (None for spinner only).
            show_bar: Whether to show progress bar.
            show_spinner: Whether to show spinner.
        """
        self.description = description
        self.total = total
        self.show_bar = show_bar
        self.show_spinner = show_spinner
        self._progress: Progress | None = None
        self._task_id: int | None = None

    def __enter__(self) -> ProgressContext:
        """Enter context and start progress."""
        columns: list = [
            TextColumn("[progress.description]{task.description}", style="progress.description"),
        ]

        if self.show_spinner:
            columns.insert(0, SpinnerColumn(spinner_name=SPINNER_NAME, style="progress.spinner"))

        if self.show_bar and self.total is not None:
            columns.extend([
                BarColumn(bar_width=40, style="progress.bar"),
                TaskProgressColumn(),
            ])

        self._progress = Progress(*columns, console=console)
        self._progress.start()

        self._task_id = self._progress.add_task(
            self.description,
            total=self.total,
        )

        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit context and stop progress."""
        if self._progress:
            self._progress.stop()

    def update(
        self,
        advance: float | None = None,
        completed: float | None = None,
        description: str | None = None,
    ) -> None:
        """Update progress.

        Args:
            advance: Amount to advance progress.
            completed: Set completed amount directly.
            description: Update description text.
        """
        if self._progress and self._task_id is not None:
            self._progress.update(
                self._task_id,
                advance=advance,
                completed=completed,
                description=description,
            )

    def set_total(self, total: float) -> None:
        """Set total progress units.

        Args:
            total: New total value.
        """
        if self._progress and self._task_id is not None:
            self._progress.update(self._task_id, total=total)
