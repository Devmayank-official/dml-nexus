"""Error handler middleware."""

from __future__ import annotations

import sys
from typing import Callable

import click
from rich.console import Console
from rich.traceback import install as install_traceback

from dml_nexus.exceptions.base import DMLNexusError
from dml_nexus.tui.panels import create_error_panel
from dml_nexus.tui.themes import DML_NEXUS_THEME

console = Console(theme=DML_NEXUS_THEME)


def setup_exception_handlers(verbose: bool = False) -> None:
    """Setup global exception handlers.

    Args:
        verbose: Whether to show full tracebacks.
    """
    if verbose:
        install_traceback(show_locals=True, width=console.width)
    else:
        install_traceback(suppress=[click], width=console.width)


def handle_dml_nexus_error(
    ctx: click.Context,
    error: DMLNexusError,
) -> None:
    """Handle DML Nexus custom errors.

    Args:
        ctx: Click context.
        error: The DMLNexusError instance.
    """
    verbose = ctx.obj.get("verbose", False) if ctx.obj else False

    panel = create_error_panel(
        title=error.__class__.__name__,
        error_message=error.message,
        details=error.details if verbose else None,
    )

    console.print(panel)
    sys.exit(error.exit_code)


def handle_click_error(
    ctx: click.Context,
    error: click.ClickException,
) -> None:
    """Handle Click errors.

    Args:
        ctx: Click context.
        error: The Click exception.
    """
    console.print(f"[error]❌ Error: {error.format_message()}[/]")
    sys.exit(error.exit_code)


def create_error_handler(
    verbose: bool = False,
) -> Callable[[click.Context, Exception], None]:
    """Create error handler function.

    Args:
        verbose: Whether to show full tracebacks.

    Returns:
        Error handler function.
    """
    def handler(ctx: click.Context, error: Exception) -> None:
        """Handle exceptions."""
        if isinstance(error, DMLNexusError):
            handle_dml_nexus_error(ctx, error)
        elif isinstance(error, click.ClickException):
            handle_click_error(ctx, error)
        else:
            # Unexpected error
            if verbose:
                console.print_exception()
            else:
                console.print(f"[error]❌ Unexpected error: {error}[/]")
                console.print("[muted]Use --debug for full traceback[/]")
            sys.exit(1)

    return handler
