"""Telegram message formatter.

Wraps the notification template renderer with Telegram-specific formatting.
Uses existing notifications/template_renderer.py for Jinja2 templating.
"""

from __future__ import annotations

from typing import Any

from dml_nexus.notifications.template_renderer import get_template_renderer
from dml_nexus.observability.logging import get_logger
from dml_nexus.plugins.builtin.telegram.config import TelegramConfig

logger = get_logger(__name__)


class TelegramFormatter:
    """Formats Telegram notification messages.

    Uses Jinja2 templates for customizable message formatting.
    Supports both built-in templates and user-customized templates.

    Attributes:
        config: Telegram configuration.
        renderer: Template renderer instance.
    """

    def __init__(self, config: TelegramConfig | None = None) -> None:
        """Initialize Telegram formatter.

        Args:
            config: Telegram configuration.
        """
        self.config = config or TelegramConfig()
        self.renderer = get_template_renderer(
            custom_template_dir=self.config.get_template_dir()
        )

    def format_task_complete(
        self,
        task_name: str,
        duration: float = 0.0,
        output: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Format task complete notification.

        Args:
            task_name: Name of completed task.
            duration: Task duration in seconds.
            output: Task output text.
            metadata: Additional metadata.

        Returns:
            Formatted HTML message.
        """
        try:
            return self.renderer.render_task_complete(
                task_name=task_name,
                duration=duration,
                output=output,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error("format_task_complete_failed", error=str(e))
            # Fallback to simple message
            return self._fallback_task_complete(task_name, duration, output)

    def format_task_error(
        self,
        task_name: str,
        error: str,
        severity: str = "HIGH",
        duration: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Format task error notification.

        Args:
            task_name: Name of failed task.
            error: Error message.
            severity: Error severity.
            duration: Task duration before failure.
            metadata: Additional metadata.

        Returns:
            Formatted HTML message.
        """
        try:
            return self.renderer.render_task_error(
                task_name=task_name,
                error=error,
                severity=severity,
                duration=duration,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error("format_task_error_failed", error=str(e))
            return self._fallback_task_error(task_name, error)

    def format_workflow_complete(
        self,
        workflow_name: str,
        duration: float = 0.0,
        steps_completed: int = 0,
        steps_total: int = 0,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Format workflow complete notification.

        Args:
            workflow_name: Name of completed workflow.
            duration: Workflow duration in seconds.
            steps_completed: Number of steps completed.
            steps_total: Total number of steps.
            metadata: Additional metadata.

        Returns:
            Formatted HTML message.
        """
        try:
            return self.renderer.render_workflow_complete(
                workflow_name=workflow_name,
                duration=duration,
                steps_completed=steps_completed,
                steps_total=steps_total,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error("format_workflow_complete_failed", error=str(e))
            return self._fallback_workflow_complete(workflow_name, duration, steps_completed, steps_total)

    def format_workflow_error(
        self,
        workflow_name: str,
        error: str,
        severity: str = "CRITICAL",
        duration: float | None = None,
        steps_completed: int = 0,
        steps_total: int = 0,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Format workflow error notification.

        Args:
            workflow_name: Name of failed workflow.
            error: Error message.
            severity: Error severity.
            duration: Workflow duration before failure.
            steps_completed: Number of steps completed.
            steps_total: Total number of steps.
            metadata: Additional metadata.

        Returns:
            Formatted HTML message.
        """
        try:
            return self.renderer.render_workflow_error(
                workflow_name=workflow_name,
                error=error,
                severity=severity,
                duration=duration,
                steps_completed=steps_completed,
                steps_total=steps_total,
                metadata=metadata or {},
            )
        except Exception as e:
            logger.error("format_workflow_error_failed", error=str(e))
            return self._fallback_workflow_error(workflow_name, error)

    def _fallback_task_complete(
        self,
        task_name: str,
        duration: float,
        output: str | None,
    ) -> str:
        """Fallback task complete message (no template).

        Args:
            task_name: Task name.
            duration: Task duration.
            output: Task output.

        Returns:
            Simple HTML message.
        """
        msg = f"✅ <b>Task Completed</b>\n\n"
        msg += f"<b>Task:</b> <code>{task_name}</code>\n"
        msg += f"<b>Duration:</b> {duration:.2f}s\n"
        if output:
            msg += f"\n<b>Output:</b>\n<pre>{output[:500]}</pre>"
        return msg

    def _fallback_task_error(
        self,
        task_name: str,
        error: str,
    ) -> str:
        """Fallback task error message (no template).

        Args:
            task_name: Task name.
            error: Error message.

        Returns:
            Simple HTML message.
        """
        msg = f"❌ <b>Task Failed</b>\n\n"
        msg += f"<b>Task:</b> <code>{task_name}</code>\n"
        msg += f"<b>Error:</b>\n<pre>{error[:500]}</pre>"
        return msg

    def _fallback_workflow_complete(
        self,
        workflow_name: str,
        duration: float,
        steps_completed: int,
        steps_total: int,
    ) -> str:
        """Fallback workflow complete message (no template).

        Args:
            workflow_name: Workflow name.
            duration: Workflow duration.
            steps_completed: Steps completed.
            steps_total: Total steps.

        Returns:
            Simple HTML message.
        """
        msg = f"✅ <b>Workflow Completed</b>\n\n"
        msg += f"<b>Workflow:</b> <code>{workflow_name}</code>\n"
        msg += f"<b>Duration:</b> {duration:.2f}s\n"
        msg += f"<b>Steps:</b> {steps_completed}/{steps_total}\n"
        return msg

    def _fallback_workflow_error(
        self,
        workflow_name: str,
        error: str,
    ) -> str:
        """Fallback workflow error message (no template).

        Args:
            workflow_name: Workflow name.
            error: Error message.

        Returns:
            Simple HTML message.
        """
        msg = f"❌ <b>Workflow Failed</b>\n\n"
        msg += f"<b>Workflow:</b> <code>{workflow_name}</code>\n"
        msg += f"<b>Error:</b>\n<pre>{error[:500]}</pre>"
        return msg


__all__ = ["TelegramFormatter"]
