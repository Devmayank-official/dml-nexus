"""Integration tests for Telegram notifications.

Tests for notifications/channels/telegram.py and related modules.
"""

from __future__ import annotations

import os
import pytest
from pathlib import Path

from dml_nexus.notifications.channels.telegram import TelegramNotifier
from dml_nexus.notifications.template_renderer import NotificationTemplateRenderer
from dml_nexus.notifications.formatter import NotificationFormatter


class TestTelegramNotifier:
    """Test Telegram notifier."""

    def test_notifier_creation(self) -> None:
        """Test TelegramNotifier creation."""
        config = {
            "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
            "chat_id": "987654321",
        }
        notifier = TelegramNotifier(config)
        assert notifier is not None

    def test_notifier_validate_config(self) -> None:
        """Test TelegramNotifier config validation."""
        config = {
            "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
            "chat_id": "987654321",
        }
        notifier = TelegramNotifier(config)
        is_valid, error = notifier.validate_config()
        assert is_valid is True

    def test_notifier_initialize(self) -> None:
        """Test TelegramNotifier initialization."""
        config = {
            "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
            "chat_id": "987654321",
        }
        notifier = TelegramNotifier(config)
        result = notifier.initialize()
        assert result is True

    def test_notifier_build_message(self) -> None:
        """Test TelegramNotifier message building."""
        from dml_nexus.notifications.base import Notification, NotificationPriority
        
        config = {
            "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
            "chat_id": "987654321",
        }
        notifier = TelegramNotifier(config)
        
        notification = Notification(
            title="Test",
            message="Test message",
            channel="telegram",
            priority=NotificationPriority.NORMAL,
        )
        
        message = notifier._build_message(notification)
        assert "Test" in message
        assert "Test message" in message

    def test_notifier_escape_html(self) -> None:
        """Test HTML escaping in Telegram messages."""
        config = {
            "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
            "chat_id": "987654321",
        }
        notifier = TelegramNotifier(config)
        
        # Test basic escaping
        assert notifier._escape_html("<test>") == "&lt;test&gt;"
        assert notifier._escape_html("A & B") == "A &amp; B"


class TestTemplateRenderer:
    """Test template renderer."""

    def test_renderer_creation(self) -> None:
        """Test NotificationTemplateRenderer creation."""
        renderer = NotificationTemplateRenderer()
        assert renderer is not None

    def test_renderer_render_method(self) -> None:
        """Test NotificationTemplateRenderer render method."""
        renderer = NotificationTemplateRenderer()
        
        # Test rendering with required template variables
        result = renderer.render("task_complete.html.j2", 
                                  task_name="test",
                                  status="Success",
                                  duration=10.5)
        assert "test" in result or "Success" in result


class TestNotificationFormatter:
    """Test notification formatter."""

    def test_formatter_creation(self) -> None:
        """Test NotificationFormatter creation."""
        formatter = NotificationFormatter()
        assert formatter is not None

    def test_formatter_format_console(self) -> None:
        """Test console formatting."""
        from dml_nexus.notifications.base import Notification, NotificationPriority
        from datetime import datetime
        
        formatter = NotificationFormatter()
        notification = Notification(
            title="Test Notification",
            message="Test message",
            channel="console",
            priority=NotificationPriority.NORMAL,
            timestamp=datetime.now(),
        )
        
        result = formatter.format_console(notification)
        assert "Test Notification" in result
        assert "Test message" in result

    def test_formatter_format_markdown(self) -> None:
        """Test markdown formatting."""
        from dml_nexus.notifications.base import Notification, NotificationPriority
        from datetime import datetime
        
        formatter = NotificationFormatter()
        notification = Notification(
            title="Test",
            message="Message",
            channel="markdown",
            priority=NotificationPriority.NORMAL,
            timestamp=datetime.now(),
        )
        
        result = formatter.format_markdown(notification)
        assert "Test" in result
        assert "Message" in result

    def test_formatter_format_html(self) -> None:
        """Test HTML formatting."""
        from dml_nexus.notifications.base import Notification, NotificationPriority
        from datetime import datetime
        
        formatter = NotificationFormatter()
        notification = Notification(
            title="HTML Test",
            message="HTML Message",
            channel="html",
            priority=NotificationPriority.NORMAL,
            timestamp=datetime.now(),
        )
        
        result = formatter.format_html(notification)
        assert "HTML Test" in result
        assert "HTML Message" in result
        assert "<div" in result
        assert "</div>" in result


__all__ = [
    "TestTelegramNotifier",
    "TestTemplateRenderer",
    "TestNotificationFormatter",
]
