"""Template renderer for Telegram notifications.

Provides Jinja2-based template rendering for customizable notification messages.
Supports user-provided custom templates with fallback to built-in defaults.

Usage:
    renderer = NotificationTemplateRenderer()
    html = renderer.render_task_complete(
        task_name="build",
        duration=42.5,
        output="Build succeeded",
    )
"""

from __future__ import annotations

import socket
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape, TemplateNotFound

from dml_nexus.constants import VERSION
from dml_nexus.notifications.base import NotificationPriority
from dml_nexus.notifications.telegram_utils import escape_html_for_telegram
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


class EventType:
    """Event type constants for notifications."""

    TASK_COMPLETE = "✅ TASK_COMPLETE"
    TASK_ERROR = "❌ TASK_ERROR"
    WORKFLOW_COMPLETE = "✅ WORKFLOW_COMPLETE"
    WORKFLOW_ERROR = "❌ WORKFLOW_ERROR"

    @staticmethod
    def get_value(event_type: str) -> str:
        """Get string value from event type."""
        return event_type if isinstance(event_type, str) else str(event_type)


# Default template mappings
DEFAULT_TEMPLATES = {
    "task_complete": "task_complete.html.j2",
    "task_error": "task_error.html.j2",
    "workflow_complete": "workflow_complete.html.j2",
    "workflow_error": "workflow_error.html.j2",
}


class NotificationTemplateRenderer:
    """Renders notification messages using Jinja2 templates.

    Searches for templates in:
    1. User custom directory (~/.dml-nexus/telegram/templates/)
    2. Built-in templates (src/dml_nexus/notifications/templates/)

    Attributes:
        custom_template_dir: Path to user's custom template directory.
        builtin_template_dir: Path to built-in template directory.
        env: Jinja2 environment instance.
    """

    def __init__(
        self,
        custom_template_dir: Path | None = None,
    ) -> None:
        """Initialize template renderer.

        Args:
            custom_template_dir: Optional path to user's custom templates.
                Defaults to ~/.dml-nexus/telegram/templates/
        """
        # Determine template directories
        if custom_template_dir is None:
            self.custom_template_dir = (
                Path.home() / ".dml-nexus" / "telegram" / "templates"
            )
        else:
            self.custom_template_dir = custom_template_dir

        self.builtin_template_dir = Path(__file__).parent / "templates"

        # Setup Jinja2 environment with both search paths
        search_paths = [
            str(self.custom_template_dir),
            str(self.builtin_template_dir),
        ]

        self.env = Environment(
            loader=FileSystemLoader(search_paths),
            autoescape=select_autoescape(["html", "j2"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

        # Register custom filters
        self.env.filters["e"] = escape_html_for_telegram

        logger.debug(
            "template_renderer_initialized",
            custom_dir=str(self.custom_template_dir),
            builtin_dir=str(self.builtin_template_dir),
        )

    def _get_common_context(
        self,
        hostname: str | None = None,
        os_type: str | None = None,
        timestamp: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Get common context variables for all templates.

        Args:
            hostname: System hostname (auto-detected if not provided).
            os_type: Operating system type (auto-detected if not provided).
            timestamp: ISO 8601 timestamp (auto-generated if not provided).
            metadata: Additional metadata to include.

        Returns:
            Dictionary with common template variables.
        """
        return {
            "hostname": hostname or socket.gethostname(),
            "os_type": os_type or platform.system(),
            "timestamp": timestamp or datetime.now(timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            ),
            "metadata": metadata or {},
            "version": VERSION,
        }

    def render(
        self,
        template_name: str,
        **context: Any,
    ) -> str:
        """Render a notification template.

        Args:
            template_name: Name of template to render (e.g., "task_complete").
            **context: Template context variables.

        Returns:
            Rendered HTML message string.

        Raises:
            TemplateNotFound: If template doesn't exist in any search path.
        """
        try:
            template = self.env.get_template(template_name)
            return template.render(**context).strip()
        except TemplateNotFound as e:
            logger.error("template_not_found", template=template_name, error=str(e))
            raise

    def render_task_complete(
        self,
        task_name: str,
        duration: float = 0.0,
        output: str | None = None,
        hostname: str | None = None,
        os_type: str | None = None,
        timestamp: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Render task complete notification.

        Args:
            task_name: Name of completed task.
            duration: Task duration in seconds.
            output: Task output text (optional).
            hostname: System hostname (auto-detected if not provided).
            os_type: Operating system (auto-detected if not provided).
            timestamp: Timestamp (auto-generated if not provided).
            metadata: Additional metadata.

        Returns:
            Rendered HTML message.
        """
        context = self._get_common_context(hostname, os_type, timestamp, metadata)
        context.update(
            {
                "event_type": EventType.TASK_COMPLETE,
                "task_name": task_name,
                "status": "Success",
                "duration": duration,
                "output": output,
            }
        )
        return self.render("task_complete.html.j2", **context)

    def render_task_error(
        self,
        task_name: str,
        error: str,
        severity: str = "HIGH",
        duration: float | None = None,
        hostname: str | None = None,
        os_type: str | None = None,
        timestamp: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Render task error notification.

        Args:
            task_name: Name of failed task.
            error: Error message/traceback.
            severity: Error severity (LOW, MEDIUM, HIGH, CRITICAL).
            duration: Task duration before failure (optional).
            hostname: System hostname (auto-detected if not provided).
            os_type: Operating system (auto-detected if not provided).
            timestamp: Timestamp (auto-generated if not provided).
            metadata: Additional metadata.

        Returns:
            Rendered HTML message.
        """
        context = self._get_common_context(hostname, os_type, timestamp, metadata)
        context.update(
            {
                "event_type": EventType.TASK_ERROR,
                "task_name": task_name,
                "status": "Failed",
                "error": error,
                "severity": severity,
                "duration": duration,
            }
        )
        return self.render("task_error.html.j2", **context)

    def render_workflow_complete(
        self,
        workflow_name: str,
        duration: float = 0.0,
        steps_completed: int = 0,
        steps_total: int = 0,
        hostname: str | None = None,
        os_type: str | None = None,
        timestamp: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Render workflow complete notification.

        Args:
            workflow_name: Name of completed workflow.
            duration: Workflow duration in seconds.
            steps_completed: Number of steps completed.
            steps_total: Total number of steps.
            hostname: System hostname (auto-detected if not provided).
            os_type: Operating system (auto-detected if not provided).
            timestamp: Timestamp (auto-generated if not provided).
            metadata: Additional metadata.

        Returns:
            Rendered HTML message.
        """
        context = self._get_common_context(hostname, os_type, timestamp, metadata)
        context.update(
            {
                "event_type": EventType.WORKFLOW_COMPLETE,
                "workflow_name": workflow_name,
                "status": "Completed",
                "duration": duration,
                "steps_completed": steps_completed,
                "steps_total": steps_total,
            }
        )
        return self.render("workflow_complete.html.j2", **context)

    def render_workflow_error(
        self,
        workflow_name: str,
        error: str,
        severity: str = "CRITICAL",
        duration: float | None = None,
        steps_completed: int = 0,
        steps_total: int = 0,
        hostname: str | None = None,
        os_type: str | None = None,
        timestamp: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Render workflow error notification.

        Args:
            workflow_name: Name of failed workflow.
            error: Error message/traceback.
            severity: Error severity (LOW, MEDIUM, HIGH, CRITICAL).
            duration: Workflow duration before failure (optional).
            steps_completed: Number of steps completed before failure.
            steps_total: Total number of steps.
            hostname: System hostname (auto-detected if not provided).
            os_type: Operating system (auto-detected if not provided).
            timestamp: Timestamp (auto-generated if not provided).
            metadata: Additional metadata.

        Returns:
            Rendered HTML message.
        """
        context = self._get_common_context(hostname, os_type, timestamp, metadata)
        context.update(
            {
                "event_type": EventType.WORKFLOW_ERROR,
                "workflow_name": workflow_name,
                "status": "Failed",
                "error": error,
                "severity": severity,
                "duration": duration,
                "steps_completed": steps_completed,
                "steps_total": steps_total,
            }
        )
        return self.render("workflow_error.html.j2", **context)


# Global renderer instance
_renderer: NotificationTemplateRenderer | None = None


def get_template_renderer(
    custom_template_dir: Path | None = None,
) -> NotificationTemplateRenderer:
    """Get or create global template renderer.

    Args:
        custom_template_dir: Optional custom template directory.

    Returns:
        NotificationTemplateRenderer instance.
    """
    global _renderer
    if _renderer is None:
        _renderer = NotificationTemplateRenderer(custom_template_dir)
    return _renderer


def reset_renderer() -> None:
    """Reset global renderer instance (for testing)."""
    global _renderer
    _renderer = None


__all__ = [
    "NotificationTemplateRenderer",
    "get_template_renderer",
    "reset_renderer",
]
