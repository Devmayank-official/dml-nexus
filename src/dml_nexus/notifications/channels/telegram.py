"""Telegram notification channel.

Implements Telegram Bot API integration with:
- HTML parse mode (per Telegram Notify Skill v2.0)
- Retry with exponential backoff (3 retries, 1s/2s/4s)
- 10 second timeout
- Message truncation (4096 char limit)
- Comprehensive error handling
"""

from __future__ import annotations

import asyncio
import platform
import socket
from datetime import datetime, timezone
from typing import Any

import httpx

from dml_nexus.notifications.base import BaseNotifier, Notification, NotificationChannel, NotificationPriority
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


class TelegramNotifier(BaseNotifier):
    """Telegram bot notification sender.

    Features:
        - HTML parse mode for better formatting
        - Retry with exponential backoff
        - Message truncation (4096 char limit)
        - Comprehensive error handling
        - Hostname and OS in every message
    """

    channel = NotificationChannel.TELEGRAM
    MAX_RETRIES = 3
    TIMEOUT_SECONDS = 10
    MAX_MESSAGE_LENGTH = 4096

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """Initialize Telegram notifier.

        Args:
            config: Configuration with bot_token and chat_id.
        """
        super().__init__(config)
        self._bot_token: str | None = None
        self._chat_id: str | None = None
        self._api_url: str = ""

    def validate_config(self) -> tuple[bool, str | None]:
        """Validate Telegram configuration.

        Returns:
            Tuple of (is_valid, error_message).
        """
        import os

        bot_token = self.config.get("bot_token") or os.getenv("TELEGRAM_BOT_TOKEN")
        chat_id = self.config.get("chat_id") or os.getenv("TELEGRAM_CHAT_ID")

        if not bot_token:
            return False, "Telegram bot token not configured"

        if not chat_id:
            return False, "Telegram chat ID not configured"

        if ":" not in bot_token:
            return False, "Invalid bot token format"

        return True, None

    def initialize(self) -> bool:
        """Initialize Telegram notifier with config.

        Returns:
            True if initialized successfully.
        """
        import os

        self._bot_token = self.config.get("bot_token") or os.getenv("TELEGRAM_BOT_TOKEN")
        self._chat_id = self.config.get("chat_id") or os.getenv("TELEGRAM_CHAT_ID")

        if self._bot_token and self._chat_id:
            self._api_url = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
            return super().initialize()

        return False

    def _build_message(self, notification: Notification) -> str:
        """Build HTML-formatted message.

        Args:
            notification: Notification to format.

        Returns:
            HTML-formatted message string.

        Note:
            If notification.message already contains full HTML (from template),
            use it as-is without adding headers/footers.
            Only add formatting for legacy non-template messages.
        """
        # Check if message is from template (contains HTML tags)
        is_template_message = "<" in notification.message and ">" in notification.message

        if is_template_message:
            # Message from template - use as-is, just add priority emoji if needed
            priority_emoji = {
                NotificationPriority.LOW: "🟢",
                NotificationPriority.NORMAL: "🟡",
                NotificationPriority.HIGH: "🟠",
                NotificationPriority.CRITICAL: "🔴",
            }.get(notification.priority, "🔵")

            # Template already has event type, host, time - don't duplicate
            # Just return the template message
            return notification.message

        # Legacy message formatting (non-template)
        priority_emoji = {
            NotificationPriority.LOW: "🟢",
            NotificationPriority.NORMAL: "🟡",
            NotificationPriority.HIGH: "🟠",
            NotificationPriority.CRITICAL: "🔴",
        }.get(notification.priority, "🔵")

        # Get system info
        hostname = socket.gethostname()
        os_type = platform.system()

        # Get timestamp
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        # Build HTML message
        html = f"{priority_emoji} <b>{notification.title}</b>\n\n"
        html += f"🖥️ <b>Host:</b> {hostname} ({os_type})\n"
        html += f"⏱️ <b>Time:</b> {timestamp}\n\n"
        html += self._escape_html(notification.message)

        # Only escape metadata values (user-provided, may contain special chars)
        if notification.metadata:
            html += "\n\n"
            for key, value in notification.metadata.items():
                html += f"• <b>{self._escape_html(str(key))}:</b> {self._escape_html(str(value))}\n"

        # Truncate if too long
        if len(html) > self.MAX_MESSAGE_LENGTH:
            html = html[:self.MAX_MESSAGE_LENGTH - 100] + "\n\n... (truncated)"

        return html

    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters.

        Args:
            text: Text to escape.

        Returns:
            Escaped text safe for HTML.
        """
        if not text:
            return ""
        return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    async def send(self, notification: Notification) -> bool:
        """Send notification via Telegram with retry.

        Args:
            notification: Notification to send.

        Returns:
            True if sent successfully.
        """
        if not self.is_initialized:
            if not self.initialize():
                notification.error = "Telegram notifier not initialized"
                logger.warning("telegram_not_initialized")
                return False

        html_message = self._build_message(notification)

        # Retry with exponential backoff
        last_error = None
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=self.TIMEOUT_SECONDS) as client:
                    response = await client.post(
                        self._api_url,
                        json={
                            "chat_id": self._chat_id,
                            "text": html_message,
                            "parse_mode": "HTML",
                        },
                    )
                    response.raise_for_status()
                    result = response.json()

                    if result.get("ok"):
                        notification.delivered = True
                        logger.info(
                            "telegram_notification_sent",
                            chat_id=self._chat_id,
                            title=notification.title,
                        )
                        return True
                    else:
                        error_msg = result.get("description", "Unknown error")
                        notification.error = f"Telegram API error: {error_msg}"
                        logger.error("telegram_api_error", error=error_msg)
                        return False

            except httpx.TimeoutException as e:
                last_error = f"Timeout (attempt {attempt}/{self.MAX_RETRIES})"
                logger.warning("telegram_timeout", attempt=attempt, error=str(e))
                if attempt < self.MAX_RETRIES:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    continue

            except httpx.HTTPError as e:
                last_error = f"HTTP error: {e}"
                logger.error("telegram_http_error", error=str(e))
                notification.error = last_error
                return False

            except Exception as e:
                last_error = f"Unexpected error: {e}"
                logger.error("telegram_unexpected_error", error=str(e))
                notification.error = last_error
                return False

        # All retries exhausted
        notification.error = f"Failed after {self.MAX_RETRIES} retries: {last_error}"
        logger.error("telegram_all_retries_failed", error=last_error)
        return False

    def send_sync(self, notification: Notification) -> bool:
        """Send notification synchronously.

        Args:
            notification: Notification to send.

        Returns:
            True if sent successfully.
        """
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        return loop.run_until_complete(self.send(notification))


# Synchronous send function for CLI usage
def send_telegram_message(
    message: str,
    bot_token: str | None = None,
    chat_id: str | None = None,
    title: str = "DML Nexus Orchestration Alert",
    priority: str = "normal",
    event_type: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> bool:
    """Send a Telegram message synchronously.

    Args:
        message: Message text.
        bot_token: Telegram bot token (or set TELEGRAM_BOT_TOKEN env var).
        chat_id: Telegram chat ID (or set TELEGRAM_CHAT_ID env var).
        title: Message title.
        priority: Message priority (low, normal, high, critical).
        event_type: Optional event type label (TASK_COMPLETE, TASK_ERROR, etc.).
        metadata: Optional metadata dictionary.

    Returns:
        True if sent successfully.
    """
    import os

    # Get credentials from parameters or environment
    token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN")
    cid = chat_id or os.getenv("TELEGRAM_CHAT_ID")

    if not token or not cid:
        logger.debug("telegram_credentials_not_configured")
        return False

    # Create notifier
    notifier = TelegramNotifier({
        "bot_token": token,
        "chat_id": cid,
    })

    if not notifier.initialize():
        logger.warning("telegram_notifier_init_failed")
        return False

    # Create notification
    from dml_nexus.notifications.base import Notification, NotificationChannel, NotificationPriority

    priority_map = {
        "low": NotificationPriority.LOW,
        "normal": NotificationPriority.NORMAL,
        "high": NotificationPriority.HIGH,
        "critical": NotificationPriority.CRITICAL,
    }

    # Prepend event type to title if provided
    full_title = f"{event_type} {title}" if event_type else title

    notification = Notification(
        title=full_title,
        message=message,
        channel=NotificationChannel.TELEGRAM,
        priority=priority_map.get(priority.lower(), NotificationPriority.NORMAL),
        metadata=metadata or {},
    )

    return notifier.send_sync(notification)
