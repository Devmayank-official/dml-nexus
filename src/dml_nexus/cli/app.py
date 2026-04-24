"""Main CLI application entry point.

DML Nexus CLI: High-Performance Workflow Orchestration Engine.
Uses Click for CLI framework with typed dependency injection via AppContainer.
"""

from __future__ import annotations

import signal
import sys
from typing import Any

import click
from rich.console import Console
from rich.traceback import install as install_traceback

from dml_nexus.cli.container import AppContainer
from dml_nexus.cli.middleware.ci_detector import (
    is_ci,
    should_auto_confirm,
    should_disable_colors,
)
from dml_nexus.cli.middleware.error_handler import (
    create_error_handler,
    handle_click_error,
    handle_dml_nexus_error,
    setup_exception_handlers,
)
from dml_nexus.cli.middleware.single_instance import (
    SingleInstanceError,
    SingleInstanceLock,
)
from dml_nexus.cli.middleware.version_check import VersionChecker
from dml_nexus.constants import (
    APP_DISPLAY_NAME,
    EXIT_INTERRUPTED,
    EXIT_SUCCESS,
    VERSION,
    COLOR_ERROR,
)
from dml_nexus.exceptions.base import DMLNexusBaseException
from dml_nexus.observability.logging import get_logger, setup_logging
from dml_nexus.utilities.platform_utils import IS_WINDOWS

logger = get_logger(__name__)

# Fix Windows console encoding
if IS_WINDOWS:
    try:
        # Set UTF-8 encoding for Windows console
        sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
        sys.stderr.reconfigure(encoding='utf-8')  # type: ignore
        # Set Windows console to use UTF-8 code page
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)  # type: ignore
    except Exception:
        # Fallback - continue without reconfiguration
        pass

# Configure console for Windows compatibility
console = Console(legacy_windows=IS_WINDOWS, force_terminal=IS_WINDOWS)

# Setup Rich traceback - suppress by default, show only in debug mode
install_traceback(show_locals=False, suppress=[click], width=100)


@click.group(invoke_without_command=True)
@click.version_option(version=VERSION, prog_name=APP_DISPLAY_NAME)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Enable verbose output",
)
@click.option(
    "--debug",
    is_flag=True,
    help="Enable debug mode",
)
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json", "jsonl", "csv", "plain"]),
    default="table",
    help="Output format",
)
@click.option(
    "--profile", "-p",
    default="default",
    help="Profile to use",
)
@click.option(
    "--config",
    type=click.Path(exists=True),
    help="Path to configuration file",
)
@click.option(
    "--no-color",
    is_flag=True,
    help="Disable color output",
)
@click.pass_context
def cli(
    ctx: click.Context,
    verbose: bool,
    debug: bool,
    output: str,
    profile: str,
    config: str | None,
    no_color: bool,
) -> None:
    """DML Nexus: High-Performance Workflow Orchestration Engine.

    \b
    A distributed-grade automation platform engineered for high-concurrency environments.
    - Multi-tier (L1/L2/L3) caching architecture
    - Topological dependency resolution and parallel execution
    - Deterministic foundation for mission-critical DevOps pipelines
    - Cryptographic audit logging and OS-level secret management
    - Adaptive AI routing with resilient fallback chains

    \b
    Examples:
      dml-nexus init
      dml-nexus task run build
      dml-nexus workflow run deploy.yaml
      dml-nexus ai route "optimize this workflow"
    """
    # Initialize typed DI container
    container = AppContainer()
    ctx.obj = container

    # Store CLI flags in container
    container.verbose = verbose
    container.debug = debug
    container.output_format = output
    container.profile = profile
    container.no_color = no_color

    # Setup logging
    log_level = "DEBUG" if debug else ("INFO" if verbose else "WARNING")
    setup_logging(level=log_level, rich_console=console)

    # Setup exception handlers
    setup_exception_handlers(verbose=debug)

    # CI detection → auto-confirm
    if is_ci():
        container.auto_confirm = should_auto_confirm()
        if should_disable_colors():
            container.no_color = True
            console.no_color = True

    # Acquire single instance lock (skip for system commands)
    try:
        lock = SingleInstanceLock()
        lock.acquire()
        container.single_instance_lock = lock
        logger.debug("single_instance_lock_acquired")
    except SingleInstanceError:
        # Another instance running - allow for read-only commands
        logger.warning("single_instance_lock_failed")

    # Non-blocking version check (only in debug mode)
    if debug:
        try:
            checker = VersionChecker()
            checker.check_for_updates()
        except Exception as e:
            logger.debug("version_check_failed", error=str(e))

    if no_color:
        console.no_color = True

    logger.info(
        "cli_started",
        version=VERSION,
        profile=profile,
        debug=debug,
        verbose=verbose,
    )


@cli.result_callback()
@click.pass_context
def cleanup(ctx: click.Context, *args: Any, **kwargs: Any) -> None:
    """Cleanup resources after CLI execution."""
    container: AppContainer = ctx.obj
    container.close()
    logger.info("cli_ended")


# Import and register command groups
from dml_nexus.cli.commands import (
    ai,
    compliance,
    config,
    init,
    notify,
    plugin,
    profile,
    storage,
    system,
    task,
    workflow,
)

# Import new commands
from dml_nexus.cli.commands.serve import serve_cmd
from dml_nexus.cli.commands.scheduler import scheduler_cmd
from dml_nexus.cli.commands.metrics import metrics_cmd, metrics_export_cmd, metrics_alerts_cmd

cli.add_command(init.init_cmd)
cli.add_command(profile.profile_cmd)
cli.add_command(task.task_cmd)
cli.add_command(workflow.workflow_cmd)
cli.add_command(plugin.plugin_cmd)
cli.add_command(ai.ai_cmd)
cli.add_command(config.config_cmd)
cli.add_command(system.system_cmd)
cli.add_command(storage.storage_cmd)
cli.add_command(compliance.compliance_cmd)
cli.add_command(notify.notify_cmd)
# New commands
cli.add_command(serve_cmd)
cli.add_command(scheduler_cmd)
cli.add_command(metrics_cmd)
cli.add_command(metrics_export_cmd)
cli.add_command(metrics_alerts_cmd)


def main() -> int:
    """Main entry point.

    Returns:
        Exit code.
    """
    # Setup signal handlers for graceful shutdown
    def handle_interrupt(signum: int, frame: Any) -> None:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(EXIT_INTERRUPTED)

    signal.signal(signal.SIGINT, handle_interrupt)
    if sys.platform != "win32":
        signal.signal(signal.SIGTERM, handle_interrupt)

    try:
        cli()
        return EXIT_SUCCESS
    except click.exceptions.Exit as e:
        # Click exit - don't show error
        return e.exit_code or 0
    except SingleInstanceError as e:
        # Single instance error - show friendly message
        console.print(f"[yellow]⚠️  {e}[/]")
        return 2
    except DMLNexusBaseException as e:
        # DML Nexus custom exception
        try:
            ctx = click.get_current_context(silent=True)
            if ctx:
                container: AppContainer = ctx.obj
                debug = container.debug
            else:
                debug = False
        except Exception:
            debug = False

        if debug:
            logger.exception("cli_crashed", error=str(e), error_code=e.error_code)
            console.print_exception(show_locals=True)
        else:
            console.print(
                f"\n[{COLOR_ERROR}]❌ Error [{e.error_code}]: {e.message}[/{COLOR_ERROR}]"
            )
            if e.details:
                for key, value in e.details.items():
                    console.print(f"  [dim]{key}: {value}[/]")
            console.print("[muted]Hint: Use --debug for full traceback[/muted]")
        return e.exit_code
    except Exception as e:
        # Check if debug mode is enabled
        try:
            ctx = click.get_current_context(silent=True)
            debug = ctx.obj.debug if ctx and hasattr(ctx.obj, 'debug') else False
        except Exception:
            debug = False

        if debug:
            # Show full traceback in debug mode
            logger.exception("cli_crashed", error=str(e))
            console.print_exception(show_locals=True)
        else:
            # Show clean error message
            error_type = type(e).__name__
            error_msg = str(e)
            # Clean up error message - remove ANSI codes and show only essential info
            import re
            clean_msg = re.sub(r'\x1b\[[0-9;]*m', '', error_msg)  # Remove ANSI codes
            console.print(f"\n[{COLOR_ERROR}]❌ Error [{error_type}]: {clean_msg}[/{COLOR_ERROR}]")
            console.print("[muted]Hint: Use --debug for full traceback[/muted]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
