"""Logging configuration with structlog."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

import structlog
from rich.console import Console
from rich.logging import RichHandler

from dml_nexus.constants import LOG_DIR, LOG_FILE


def get_log_file_path() -> Path:
    """Get the log file path."""
    return LOG_DIR / LOG_FILE


def setup_logging(
    level: str = "INFO",
    log_file: Path | None = None,
    rich_console: Console | None = None,
    json_format: bool = False,
) -> None:
    """Configure structured logging for the application.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_file: Optional path to log file. Defaults to platform-specific log dir.
        rich_console: Optional Rich console instance for output.
        json_format: If True, use JSON format for logs.
    """
    if log_file is None:
        log_file = get_log_file_path()

    if rich_console is None:
        rich_console = Console(file=sys.stderr)

    # Ensure log directory exists
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Configure logging level
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Create handlers
    handlers: list[logging.Handler] = []

    # File handler (always JSON format for machine readability)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(log_level)
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(file_formatter)
    handlers.append(file_handler)

    # Console handler (Rich with formatting)
    console_handler = RichHandler(
        console=rich_console,
        rich_tracebacks=True,
        tracebacks_show_locals=log_level == logging.DEBUG,
        markup=True,
    )
    console_handler.setLevel(log_level)
    handlers.append(console_handler)

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format="%(message)s" if not json_format else "%(asctime)s %(message)s",
        datefmt="[%X]",
        handlers=handlers,
    )

    # Configure structlog
    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.UnicodeDecoder(),
    ]

    if json_format:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: Logger name (typically __name__ of the module).

    Returns:
        Configured structlog logger instance.
    """
    return structlog.get_logger(name)


__all__ = ["setup_logging", "get_logger", "get_log_file_path"]
