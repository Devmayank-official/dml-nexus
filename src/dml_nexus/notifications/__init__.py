"""Notifications package - Multi-channel notification system.

DML Nexus: High-Performance Workflow Orchestration Engine Notification System:
    - Multi-channel support (Telegram, Console, future: Discord, Slack, Email)
    - Jinja2 template-based message formatting
    - Retry with exponential backoff
    - HTML/Markdown formatting support

Usage:
    from dml_nexus.notifications import (
        NotificationManager,
        NotificationChannel,
        NotificationPriority,
        send_telegram_message,
    )
    
    # Send notification
    manager = NotificationManager()
    manager.send_sync(
        title="Task Complete",
        message="Build succeeded",
        channels=[NotificationChannel.TELEGRAM],
    )
"""

from dml_nexus.notifications.base import BaseNotifier, NotificationChannel, NotificationPriority
from dml_nexus.notifications.channels.telegram import send_telegram_message
from dml_nexus.notifications.formatter import NotificationFormatter
from dml_nexus.notifications.manager import (
    NotificationManager,
    get_notification_manager,
    notify,
)

__all__ = [
    # Base
    "BaseNotifier",
    "NotificationChannel",
    "NotificationPriority",
    # Manager
    "NotificationManager",
    "get_notification_manager",
    "notify",
    # Formatter
    "NotificationFormatter",
    # Channels
    "send_telegram_message",
]
