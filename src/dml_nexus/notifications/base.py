"""Base notifier abstract class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class NotificationChannel(str, Enum):
    """Notification channel types."""

    TELEGRAM = "telegram"
    DISCORD = "discord"
    SLACK = "slack"
    EMAIL = "email"
    CONSOLE = "console"


class NotificationPriority(str, Enum):
    """Notification priority levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Notification:
    """Notification message structure."""

    title: str
    message: str
    channel: NotificationChannel
    priority: NotificationPriority = NotificationPriority.NORMAL
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    delivered: bool = False
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert notification to dictionary."""
        return {
            "title": self.title,
            "message": self.message,
            "channel": self.channel.value,
            "priority": self.priority.value,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat(),
            "delivered": self.delivered,
            "error": self.error,
        }


class BaseNotifier(ABC):
    """Abstract base class for notification channels."""

    channel: NotificationChannel

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """Initialize notifier.

        Args:
            config: Channel-specific configuration.
        """
        self.config = config or {}
        self._initialized = False

    @abstractmethod
    async def send(self, notification: Notification) -> bool:
        """Send a notification.

        Args:
            notification: Notification to send.

        Returns:
            True if sent successfully.
        """
        pass

    @abstractmethod
    def validate_config(self) -> tuple[bool, str | None]:
        """Validate channel configuration.

        Returns:
            Tuple of (is_valid, error_message).
        """
        pass

    def initialize(self) -> bool:
        """Initialize the notifier.

        Returns:
            True if initialized successfully.
        """
        is_valid, error = self.validate_config()
        if not is_valid:
            self._initialized = False
            return False

        self._initialized = True
        return True

    @property
    def is_initialized(self) -> bool:
        """Check if notifier is initialized."""
        return self._initialized
