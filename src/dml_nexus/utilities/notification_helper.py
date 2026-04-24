"""Notification helper utilities.

Provides convenience functions for sending notifications from CLI commands.
Implements Telegram Notify Skill v2.0 requirements:
- Event type labels (TASK_COMPLETE, TASK_ERROR, etc.)
- Hostname and OS in every message
- Timestamp with timezone
- Message truncation (4096 char limit)
- Template-based message formatting
"""

from __future__ import annotations

import os
import socket
import platform
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from dml_nexus.config.schema import AppConfig
from dml_nexus.notifications.base import NotificationChannel, NotificationPriority
from dml_nexus.notifications.template_renderer import get_template_renderer
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


class EventType(Enum):
    """Event type enumeration for notifications."""

    # Task events
    TASK_COMPLETE = "✅ TASK_COMPLETE"
    TASK_ERROR = "❌ TASK_ERROR"
    TASK_STARTED = "🚀 TASK_STARTED"

    # Workflow events
    WORKFLOW_COMPLETE = "✅ WORKFLOW_COMPLETE"
    WORKFLOW_ERROR = "❌ WORKFLOW_ERROR"
    WORKFLOW_STARTED = "🚀 WORKFLOW_STARTED"
    WORKFLOW_STEP_COMPLETE = "✅ STEP_COMPLETE"
    WORKFLOW_STEP_FAILED = "❌ STEP_FAILED"

    # System events
    SYSTEM_ERROR = "❌ SYSTEM_ERROR"
    SYSTEM_WARNING = "⚠️ SYSTEM_WARNING"
    SYSTEM_INFO = "ℹ️ SYSTEM_INFO"

    # Deployment events
    DEPLOY_STARTED = "🚀 DEPLOY_STARTED"
    DEPLOY_COMPLETE = "✅ DEPLOY_COMPLETE"
    DEPLOY_FAILED = "❌ DEPLOY_FAILED"
    DEPLOY_ROLLBACK = "⚠️ DEPLOY_ROLLBACK"

    @property
    def value(self) -> str:
        """Get the string value of the event type."""
        return self._value_


def escape_html_for_telegram(text: str) -> str:
    """Escape HTML special characters for Telegram HTML parse mode.

    Telegram supports limited HTML subset: <b>, <strong>, <i>, <em>, <u>, <ins>,
    <s>, <strike>, <del>, <a>, <code>, <pre>, <span>.

    This function escapes &, <, > to prevent HTML injection while allowing
    intentional HTML tags added by template system.

    Args:
        text: Text to escape.

    Returns:
        Text with HTML special characters escaped.

    Example:
        >>> escape_html_for_telegram("<script>alert('x')</script>")
        '&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt;'
    """
    if not text:
        return ""
    # Must escape & first, then < and > (order matters)
    return (str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;"))


def send_notification(
    title: str,
    message: str,
    config: AppConfig | None = None,
    channel: str | None = None,
    priority: NotificationPriority = NotificationPriority.NORMAL,
    metadata: dict[str, Any] | None = None,
    event_type: str | None = None,
) -> bool:
    """Send a notification using configured channels.

    Args:
        title: Notification title.
        message: Notification message.
        config: Optional app configuration (uses env vars if not provided).
        channel: Override channel (telegram, console).
        priority: Notification priority.
        metadata: Additional metadata.
        event_type: Optional event type label.

    Returns:
        True if notification was sent successfully.
    """
    # Check if notifications are enabled
    if config and not config.notifications.enabled:
        logger.debug("notifications_disabled")
        return False

    # Get channel from config or override
    target_channel = channel or (config.notifications.channel if config else "telegram")

    # Get Telegram credentials
    bot_token = None
    chat_id = None

    if config:
        bot_token = config.notifications.telegram_bot_token
        chat_id = config.notifications.telegram_chat_id

    # Fallback to environment variables
    if not bot_token:
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not chat_id:
        chat_id = os.getenv("TELEGRAM_CHAT_ID")

    # If no credentials, skip notification (not an error)
    if not bot_token or not chat_id:
        logger.debug("telegram_credentials_not_configured")
        return False

    try:
        # For Telegram, use direct send function
        if target_channel.lower() == "telegram":
            from dml_nexus.notifications.channels.telegram import send_telegram_message

            # Convert priority to string if it's an enum
            priority_str = priority.value if hasattr(priority, 'value') else str(priority)

            # Add system info to metadata
            full_metadata = metadata or {}
            full_metadata["host"] = socket.gethostname()
            full_metadata["os"] = platform.system()
            full_metadata["timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

            return send_telegram_message(
                message=message,
                bot_token=bot_token,
                chat_id=chat_id,
                title=title,
                priority=priority_str,
                event_type=event_type,
                metadata=full_metadata,
            )

        # For console, just print
        elif target_channel.lower() == "console":
            from dml_nexus.notifications.manager import NotificationManager
            manager = NotificationManager()
            result = manager.send_sync(
                title=title,
                message=message,
                channels=[NotificationChannel.CONSOLE],
                priority=priority,
                metadata=metadata,
            )
            return result.get(NotificationChannel.CONSOLE, False)

        return False

    except Exception as e:
        logger.error("notification_error", error=str(e))
        # Notification failure must NEVER crash main task
        return False


def send_task_notification(
    task_name: str,
    success: bool,
    duration: float | None = None,
    output: str | None = None,
    error: str | None = None,
    config: AppConfig | None = None,
    use_template: bool = True,
) -> bool:
    """Send task completion notification.

    Args:
        task_name: Name of the task.
        success: Whether task succeeded.
        duration: Task duration in seconds.
        output: Task output.
        error: Error message if failed.
        config: App configuration.
        use_template: Use Jinja2 template (True) or legacy formatting (False).

    Returns:
        True if notification was sent.
    """
    # Check config for auto-notify
    if config and not config.notifications.enabled:
        logger.debug("notifications_disabled")
        return False

    if config:
        if success and not config.notifications.on_task_success:
            logger.debug("task_success_notification_disabled")
            return False
        if not success and not config.notifications.on_task_failure:
            logger.debug("task_failure_notification_disabled")
            return False

    # Determine event type
    event_type = EventType.TASK_COMPLETE if success else EventType.TASK_ERROR

    if use_template:
        # Use template-based rendering
        try:
            renderer = get_template_renderer()
            if success:
                message = renderer.render_task_complete(
                    task_name=task_name,
                    duration=duration or 0.0,
                    output=output,
                    # Don't pass metadata - template already includes all fields
                )
            else:
                message = renderer.render_task_error(
                    task_name=task_name,
                    error=error or "Unknown error",
                    severity="HIGH",
                    duration=duration,
                    # Don't pass metadata - template already includes all fields
                )
        except Exception as e:
            logger.error("template_render_failed", error=str(e))
            # Fallback to legacy formatting
            use_template = False

    if not use_template:
        # Legacy formatting (fallback)
        status = "Success" if success else "Failed"
        status_emoji = "✅" if success else "❌"
        title = f"Task {status}: {task_name}"

        message = f"<b>📋 Task:</b> <code>{escape_html_for_telegram(task_name)}</code>\n"
        message += f"<b>🎯 Status:</b> {status_emoji} {status}\n"

        if duration is not None:
            message += f"<b>⏱️ Duration:</b> {duration:.2f}s\n"

        if error:
            error_text = escape_html_for_telegram(error[:1000])
            message += f"\n<b>❌ Error:</b>\n<pre>{error_text}</pre>"
        elif output:
            output_text = escape_html_for_telegram(output[:1000])
            message += f"\n<b>📤 Output:</b>\n<pre>{output_text}</pre>"

        title = f"Task {status}: {task_name}"

    priority = NotificationPriority.HIGH if not success else NotificationPriority.NORMAL

    # Always use telegram channel for task notifications
    return send_notification(
        title=None,  # Title from template
        message=message,
        config=config,
        channel="telegram",
        priority=priority,
        metadata={},  # Empty - template already includes everything
        event_type=event_type.value if hasattr(event_type, 'value') else str(event_type),
    )


def send_workflow_notification(
    workflow_name: str,
    success: bool,
    duration: float | None = None,
    steps_completed: int = 0,
    steps_total: int = 0,
    error: str | None = None,
    config: AppConfig | None = None,
    use_template: bool = True,
) -> bool:
    """Send workflow completion notification.

    Args:
        workflow_name: Name of the workflow.
        success: Whether workflow succeeded.
        duration: Workflow duration in seconds.
        steps_completed: Number of steps completed.
        steps_total: Total number of steps.
        error: Error message if failed.
        config: App configuration.
        use_template: Use Jinja2 template (True) or legacy formatting (False).

    Returns:
        True if notification was sent.
    """
    # Check config for auto-notify
    if config:
        if success and not config.notifications.on_workflow_success:
            logger.debug("workflow_success_notification_disabled")
            return False
        if not success and not config.notifications.on_workflow_failure:
            logger.debug("workflow_failure_notification_disabled")
            return False

    # Determine event type
    event_type = EventType.WORKFLOW_COMPLETE if success else EventType.WORKFLOW_ERROR

    if use_template:
        # Use template-based rendering
        try:
            renderer = get_template_renderer()
            if success:
                message = renderer.render_workflow_complete(
                    workflow_name=workflow_name,
                    duration=duration or 0.0,
                    steps_completed=steps_completed,
                    steps_total=steps_total,
                    # Don't pass metadata - template already includes all fields
                )
            else:
                message = renderer.render_workflow_error(
                    workflow_name=workflow_name,
                    error=error or "Unknown error",
                    severity="CRITICAL",
                    duration=duration,
                    steps_completed=steps_completed,
                    steps_total=steps_total,
                    # Don't pass metadata - template already includes all fields
                )
        except Exception as e:
            logger.error("template_render_failed", error=str(e))
            use_template = False

    if not use_template:
        # Legacy formatting (fallback)
        status = "Completed" if success else "Failed"
        status_emoji = "✅" if success else "❌"
        title = f"Workflow {status}: {workflow_name}"

        message = f"<b>📋 Workflow:</b> <code>{escape_html_for_telegram(workflow_name)}</code>\n"
        message += f"<b>🎯 Status:</b> {status_emoji} {status}\n"

        if duration is not None:
            message += f"<b>⏱️ Duration:</b> {duration:.2f}s\n"

        if steps_total > 0:
            message += f"<b>📊 Steps:</b> {steps_completed}/{steps_total}\n"

        if error:
            error_text = escape_html_for_telegram(error[:1000])
            message += f"\n<b>❌ Error:</b>\n<pre>{error_text}</pre>"

    priority = NotificationPriority.CRITICAL if not success else NotificationPriority.NORMAL

    return send_notification(
        title=None,  # Title from template
        message=message,
        config=config,
        channel="telegram",
        priority=priority,
        metadata={},  # Empty - template already includes everything
        event_type=event_type.value if hasattr(event_type, 'value') else str(event_type),
    )


__all__ = [
    "EventType",
    "escape_html_for_telegram",
    "send_notification",
    "send_task_notification",
    "send_workflow_notification",
]
