"""Telegram Builtin Plugin for DML Nexus.

This plugin provides Telegram notification support for DML Nexus.

Features:
    - Task completion notifications
    - Workflow completion notifications
    - Error alerts
    - Customizable templates
    - HTML formatting
    - Retry with exponential backoff

Usage:
    # Configure via interactive setup
    dml-nexus notify setup

    # Or set environment variables
    export TELEGRAM_BOT_TOKEN=xxx
    export TELEGRAM_CHAT_ID=xxx

    # Test notification
    dml-nexus notify test telegram
"""

from __future__ import annotations

from dml_nexus.plugins.builtin.telegram.config import TelegramConfig
from dml_nexus.plugins.builtin.telegram.formatter import TelegramFormatter
from dml_nexus.plugins.builtin.telegram.plugin import TelegramPlugin

__all__ = [
    "TelegramPlugin",
    "TelegramConfig",
    "TelegramFormatter",
]
