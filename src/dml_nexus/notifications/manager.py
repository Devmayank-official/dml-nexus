"""Notification manager - orchestrates all notification channels."""

from __future__ import annotations

from typing import Any

from dml_nexus.config import ConfigLoader
from dml_nexus.notifications.base import BaseNotifier, Notification, NotificationChannel, NotificationPriority
from dml_nexus.notifications.formatter import NotificationFormatter
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


class NotificationManager:
    """Manages notification delivery across multiple channels.

    Features:
        - Multi-channel support (Telegram, Console, etc.)
        - Priority-based routing
        - Async/sync sending
        - Configuration via config file or environment
    """

    def __init__(self, config_loader: ConfigLoader | None = None) -> None:
        """Initialize notification manager.

        Args:
            config_loader: Optional config loader for settings.
        """
        self.config_loader = config_loader
        self._notifiers: dict[NotificationChannel, BaseNotifier] = {}
        self._enabled_channels: list[NotificationChannel] = []
        self._formatter = NotificationFormatter()

    def register_notifier(self, channel: NotificationChannel, notifier: BaseNotifier) -> None:
        """Register a notification channel.

        Args:
            channel: Notification channel.
            notifier: Notifier instance.
        """
        if notifier.initialize():
            self._notifiers[channel] = notifier
            self._enabled_channels.append(channel)
            logger.info("notification_channel_registered", channel=channel.value)
        else:
            logger.warning("notification_channel_failed", channel=channel.value)

    def unregister_notifier(self, channel: NotificationChannel) -> None:
        """Unregister a notification channel.

        Args:
            channel: Notification channel to remove.
        """
        if channel in self._notifiers:
            del self._notifiers[channel]
            if channel in self._enabled_channels:
                self._enabled_channels.remove(channel)
            logger.info("notification_channel_unregistered", channel=channel.value)

    async def send(
        self,
        title: str,
        message: str,
        channels: list[NotificationChannel] | None = None,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        metadata: dict[str, Any] | None = None,
    ) -> dict[NotificationChannel, bool]:
        """Send notification to specified channels.

        Args:
            title: Notification title.
            message: Notification message.
            channels: Channels to send to (default: all enabled).
            priority: Notification priority.
            metadata: Additional metadata.

        Returns:
            Dictionary mapping channels to success status.
        """
        notification = Notification(
            title=title,
            message=message,
            channel=NotificationChannel.CONSOLE,  # Default
            priority=priority,
            metadata=metadata or {},
        )

        results: dict[NotificationChannel, bool] = {}
        target_channels = channels or self._enabled_channels

        for channel in target_channels:
            # Check for unimplemented channels
            if channel in (NotificationChannel.DISCORD, NotificationChannel.SLACK, NotificationChannel.EMAIL):
                logger.warning(
                    "notification_channel_not_implemented",
                    channel=channel.value,
                    message=f"{channel.value} notifications are not implemented in v0.1.0. Planned for v0.2.0.",
                )
                results[channel] = False
                continue
                
            if channel not in self._notifiers:
                logger.warning("notification_channel_not_registered", channel=channel.value)
                results[channel] = False
                continue

            # Set notification channel
            notification.channel = channel

            # Send notification
            notifier = self._notifiers[channel]
            success = await notifier.send(notification)
            results[channel] = success

            if success:
                logger.info("notification_sent", channel=channel.value, title=title)
            else:
                logger.error("notification_failed", channel=channel.value, error=notification.error)

        return results

    def send_sync(
        self,
        title: str,
        message: str,
        channels: list[NotificationChannel] | None = None,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        metadata: dict[str, Any] | None = None,
    ) -> dict[NotificationChannel, bool]:
        """Send notification synchronously.

        Args:
            title: Notification title.
            message: Notification message.
            channels: Channels to send to.
            priority: Notification priority.
            metadata: Additional metadata.

        Returns:
            Dictionary mapping channels to success status.
        """
        import asyncio

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        return loop.run_until_complete(
            self.send(title, message, channels, priority, metadata)
        )

    def send_to_telegram(
        self,
        title: str,
        message: str,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        """Send notification to Telegram.

        Args:
            title: Notification title.
            message: Notification message.
            priority: Notification priority.
            metadata: Additional metadata.

        Returns:
            True if sent successfully.
        """
        results = self.send_sync(title, message, [NotificationChannel.TELEGRAM], priority, metadata)
        return results.get(NotificationChannel.TELEGRAM, False)

    def send_to_console(
        self,
        title: str,
        message: str,
        priority: NotificationPriority = NotificationPriority.NORMAL,
    ) -> None:
        """Send notification to console.

        Args:
            title: Notification title.
            message: Notification message.
            priority: Notification priority.
        """
        from rich.console import Console
        from dml_nexus.tui.themes import DML_NEXUS_THEME

        console = Console(theme=DML_NEXUS_THEME)

        priority_emoji = {
            NotificationPriority.LOW: "🟢",
            NotificationPriority.NORMAL: "🟡",
            NotificationPriority.HIGH: "🟠",
            NotificationPriority.CRITICAL: "🔴",
        }.get(priority, "🔵")

        console.print(f"[bold]{priority_emoji} {title}[/]")
        console.print(f"  {message}")

    def load_from_config(self) -> None:
        """Load notification configuration from config file."""
        if not self.config_loader:
            return

        config = self.config_loader.load()

        # Load Telegram config
        telegram_config = {
            "bot_token": config.ai.api_key,  # Reuse or add dedicated config
            "chat_id": None,  # Add to config if needed
        }

        # Check environment variables
        import os
        if os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"):
            from dml_nexus.notifications.channels.telegram import TelegramNotifier

            telegram_notifier = TelegramNotifier()
            self.register_notifier(NotificationChannel.TELEGRAM, telegram_notifier)
            logger.info("telegram_notifier_initialized_from_env")

    @property
    def enabled_channels(self) -> list[NotificationChannel]:
        """Get list of enabled notification channels."""
        return self._enabled_channels.copy()

    @property
    def available_channels(self) -> list[NotificationChannel]:
        """Get list of all registered channels."""
        return list(self._notifiers.keys())


# Global notification manager instance
_notification_manager: NotificationManager | None = None


def get_notification_manager(config_loader: ConfigLoader | None = None) -> NotificationManager:
    """Get or create global notification manager.

    Args:
        config_loader: Optional config loader.

    Returns:
        NotificationManager instance.
    """
    global _notification_manager
    if _notification_manager is None:
        _notification_manager = NotificationManager(config_loader)
        _notification_manager.load_from_config()
    return _notification_manager


def notify(
    title: str,
    message: str,
    channels: list[NotificationChannel] | None = None,
    priority: NotificationPriority = NotificationPriority.NORMAL,
) -> dict[NotificationChannel, bool]:
    """Send notification using global manager.

    Args:
        title: Notification title.
        message: Notification message.
        channels: Channels to send to.
        priority: Notification priority.

    Returns:
        Dictionary mapping channels to success status.
    """
    manager = get_notification_manager()
    return manager.send_sync(title, message, channels, priority)
