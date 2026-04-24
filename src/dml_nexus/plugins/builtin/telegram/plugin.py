"""Telegram Builtin Plugin implementation.

Implements the BasePlugin interface for Telegram notifications.
Integrates with existing notifications system (httpx-based).

Architecture:
    plugins/builtin/telegram/  → Plugin wrapper
    notifications/             → Core notification system (httpx)
    services/                  → Business logic (NO Telegram here anymore)
"""

from __future__ import annotations

from typing import Any

from dml_nexus.notifications.channels.telegram import TelegramNotifier as HttpxTelegramNotifier
from dml_nexus.notifications.manager import NotificationManager
from dml_nexus.observability.logging import get_logger
from dml_nexus.plugins.base import BasePlugin, PluginManifest
from dml_nexus.plugins.builtin.telegram.config import TelegramConfig
from dml_nexus.plugins.builtin.telegram.formatter import TelegramFormatter

logger = get_logger(__name__)


class TelegramPlugin(BasePlugin):
    """Telegram notification plugin.

    Provides Telegram notification support for DML Nexus with:
    - Task completion notifications
    - Workflow completion notifications
    - Error alerts
    - Customizable Jinja2 templates
    - HTML formatting
    - Retry with exponential backoff

    Lifecycle:
        1. on_register() - Plugin registered with app
        2. on_start() - Application startup
        3. on_complete() - Operation completed
        4. on_error() - Error occurred
        5. on_shutdown() - Application shutdown

    Example:
        plugin = TelegramPlugin()
        plugin.on_register(app)
        plugin.on_start()
    """

    name = "telegram"
    version = "0.1.0"

    def __init__(self) -> None:
        """Initialize Telegram plugin."""
        super().__init__()
        self._config: TelegramConfig | None = None
        self._formatter: TelegramFormatter | None = None
        self._notifier: HttpxTelegramNotifier | None = None
        self._notification_manager: NotificationManager | None = None

    @property
    def manifest(self) -> PluginManifest:
        """Get plugin manifest.

        Returns:
            PluginManifest instance.
        """
        return PluginManifest(
            name=self.name,
            version=self.version,
            description="Telegram notifications for DML Nexus",
            author="DML Labs",
            author_email="devmayank.inbox@gmail.com",
            homepage="https://github.com/devmayank-official/dml-nexus",
            license="Apache-2.0",
            hooks=[
                "on_task_complete",
                "on_workflow_complete",
                "on_error",
            ],
            commands=[
                "notify setup",
                "notify templates init",
            ],
            dependencies=[],
            python_requires=">=3.10",
        )

    def configure(self, config: dict[str, Any]) -> None:
        """Configure the plugin.

        Args:
            config: Configuration dictionary.
        """
        self._config = TelegramConfig.model_validate(config)
        logger.info("telegram_plugin_configured")

    def on_register(self, app: Any) -> None:
        """Called when plugin is registered.

        Args:
            app: Application instance.
        """
        logger.info("telegram_plugin_registered")

    def on_start(self) -> None:
        """Called when application starts.

        Initializes Telegram notifier if configured.
        """
        if self._config is None:
            self._config = TelegramConfig()

        # Validate configuration
        is_valid, error = self._config.validate_credentials()
        if not is_valid:
            logger.warning("telegram_plugin_not_configured", error=error)
            self._enabled = False
            return

        # Initialize formatter
        self._formatter = TelegramFormatter(self._config)

        # Initialize notifier (uses existing httpx-based implementation)
        self._notifier = HttpxTelegramNotifier()
        self._notifier.initialize()

        # Get notification manager
        self._notification_manager = NotificationManager()

        logger.info("telegram_plugin_started")

    def on_complete(self, result: Any) -> None:
        """Called when operation completes.

        Args:
            result: Operation result.
        """
        # Could send completion notification here
        pass

    def on_error(self, error: Exception, context: dict[str, Any]) -> None:
        """Called when an error occurs.

        Args:
            error: Exception that was raised.
            context: Error context.
        """
        # Send error notification if enabled
        if self._config and self._formatter:
            try:
                error_message = self._formatter.format_task_error(
                    task_name=context.get("task_name", "unknown"),
                    error=str(error),
                    severity=context.get("severity", "HIGH"),
                )
                # Would send via notifier here
                logger.debug("telegram_error_notification_prepared")
            except Exception as e:
                logger.error("telegram_error_notification_failed", error=str(e))

    def on_shutdown(self) -> None:
        """Called when application shuts down."""
        logger.info("telegram_plugin_shutdown")

    def send_task_notification(
        self,
        task_name: str,
        success: bool,
        duration: float = 0.0,
        output: str | None = None,
        error: str | None = None,
    ) -> bool:
        """Send task completion notification.

        Args:
            task_name: Name of task.
            success: Whether task succeeded.
            duration: Task duration in seconds.
            output: Task output.
            error: Error message if failed.

        Returns:
            True if notification sent successfully.
        """
        if not self._config or not self._formatter or not self._notifier:
            logger.debug("telegram_plugin_not_initialized")
            return False

        # Check if notification is enabled for this event
        task_config = self._config.notifications.get("task", {})
        if success and not getattr(task_config, "on_success", True):
            logger.debug("task_success_notification_disabled")
            return False
        if not success and not getattr(task_config, "on_failure", True):
            logger.debug("task_failure_notification_disabled")
            return False

        # Format message
        try:
            if success:
                message = self._formatter.format_task_complete(
                    task_name=task_name,
                    duration=duration,
                    output=output,
                )
            else:
                message = self._formatter.format_task_error(
                    task_name=task_name,
                    error=error or "Unknown error",
                    duration=duration if not success else None,
                )
        except Exception as e:
            logger.error("telegram_format_failed", error=str(e))
            return False

        # Send notification
        try:
            from dml_nexus.notifications.base import Notification, NotificationChannel, NotificationPriority

            notification = Notification(
                title=f"Task {'Completed' if success else 'Failed'}: {task_name}",
                message=message,
                channel=NotificationChannel.TELEGRAM,
                priority=NotificationPriority.HIGH if not success else NotificationPriority.NORMAL,
            )

            # Handle asyncio event loop
            import asyncio
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(self._notifier.send(notification))

            if result:
                logger.info("telegram_task_notification_sent", task=task_name, success=success)
            else:
                logger.error("telegram_task_notification_failed", task=task_name)

            return result

        except Exception as e:
            logger.error("telegram_send_failed", error=str(e))
            return False

    def send_workflow_notification(
        self,
        workflow_name: str,
        success: bool,
        duration: float = 0.0,
        steps_completed: int = 0,
        steps_total: int = 0,
        error: str | None = None,
    ) -> bool:
        """Send workflow completion notification.

        Args:
            workflow_name: Name of workflow.
            success: Whether workflow succeeded.
            duration: Workflow duration in seconds.
            steps_completed: Number of steps completed.
            steps_total: Total number of steps.
            error: Error message if failed.

        Returns:
            True if notification sent successfully.
        """
        if not self._config or not self._formatter or not self._notifier:
            logger.debug("telegram_plugin_not_initialized")
            return False

        # Check if notification is enabled for this event
        workflow_config = self._config.notifications.get("workflow", {})
        if success and not getattr(workflow_config, "on_success", True):
            logger.debug("workflow_success_notification_disabled")
            return False
        if not success and not getattr(workflow_config, "on_failure", True):
            logger.debug("workflow_failure_notification_disabled")
            return False

        # Format message
        try:
            if success:
                message = self._formatter.format_workflow_complete(
                    workflow_name=workflow_name,
                    duration=duration,
                    steps_completed=steps_completed,
                    steps_total=steps_total,
                )
            else:
                message = self._formatter.format_workflow_error(
                    workflow_name=workflow_name,
                    error=error or "Unknown error",
                    duration=duration if not success else None,
                    steps_completed=steps_completed,
                    steps_total=steps_total,
                )
        except Exception as e:
            logger.error("telegram_format_failed", error=str(e))
            return False

        # Send notification
        try:
            from dml_nexus.notifications.base import Notification, NotificationChannel, NotificationPriority

            notification = Notification(
                title=f"Workflow {'Completed' if success else 'Failed'}: {workflow_name}",
                message=message,
                channel=NotificationChannel.TELEGRAM,
                priority=NotificationPriority.CRITICAL if not success else NotificationPriority.NORMAL,
            )

            import asyncio
            loop = asyncio.get_event_loop()
            result = loop.run_until_complete(self._notifier.send(notification))

            if result:
                logger.info("telegram_workflow_notification_sent", workflow=workflow_name, success=success)
            else:
                logger.error("telegram_workflow_notification_failed", workflow=workflow_name)

            return result

        except Exception as e:
            logger.error("telegram_send_failed", error=str(e))
            return False

    def get_config(self) -> TelegramConfig | None:
        """Get plugin configuration.

        Returns:
            TelegramConfig instance or None.
        """
        return self._config

    def get_formatter(self) -> TelegramFormatter | None:
        """Get message formatter.

        Returns:
            TelegramFormatter instance or None.
        """
        return self._formatter

    def is_configured(self) -> bool:
        """Check if plugin is configured.

        Returns:
            True if bot token and chat ID are available.
        """
        if self._config:
            return self._config.is_configured()
        return False


__all__ = ["TelegramPlugin"]
