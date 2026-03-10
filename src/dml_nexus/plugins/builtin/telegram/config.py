"""Telegram plugin configuration schema.

Pydantic v2 configuration for Telegram plugin with:
- Runtime validation
- Type coercion
- Field constraints
- ENV variable support
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator


class TelegramBotConfig(BaseModel):
    """Telegram bot configuration."""

    token_env: str = Field(
        default="TELEGRAM_BOT_TOKEN",
        description="Environment variable containing bot token",
    )
    token: str | None = Field(
        default=None,
        description="Bot token (optional, can use env var)",
    )

    def get_token(self) -> str | None:
        """Get bot token from config or environment.

        Returns:
            Bot token string or None.
        """
        if self.token:
            return self.token
        return os.getenv(self.token_env)


class TelegramChatConfig(BaseModel):
    """Telegram chat configuration."""

    id_env: str = Field(
        default="TELEGRAM_CHAT_ID",
        description="Environment variable containing chat ID",
    )
    id: str | None = Field(
        default=None,
        description="Chat ID (optional, can use env var)",
    )

    def get_chat_id(self) -> str | None:
        """Get chat ID from config or environment.

        Returns:
            Chat ID string or None.
        """
        if self.id:
            return self.id
        return os.getenv(self.id_env)


class TelegramTaskNotifications(BaseModel):
    """Task notification settings."""

    on_success: bool = Field(
        default=True,
        description="Send notification on task success",
    )
    on_failure: bool = Field(
        default=True,
        description="Send notification on task failure",
    )
    on_started: bool = Field(
        default=False,
        description="Send notification on task start",
    )


class TelegramWorkflowNotifications(BaseModel):
    """Workflow notification settings."""

    on_success: bool = Field(
        default=True,
        description="Send notification on workflow success",
    )
    on_failure: bool = Field(
        default=True,
        description="Send notification on workflow failure",
    )
    on_started: bool = Field(
        default=False,
        description="Send notification on workflow start",
    )


class TelegramFormatConfig(BaseModel):
    """Message formatting configuration."""

    parse_mode: str = Field(
        default="HTML",
        description="Message parse mode (HTML or Markdown)",
    )
    include_logs: bool = Field(
        default=True,
        description="Include logs in error notifications",
    )
    max_log_lines: int = Field(
        default=50,
        ge=1,
        le=500,
        description="Maximum log lines to include",
    )
    max_message_length: int = Field(
        default=4096,
        ge=100,
        le=4096,
        description="Maximum message length (Telegram limit)",
    )
    truncate_output: bool = Field(
        default=True,
        description="Truncate long output messages",
    )


class TelegramAdvancedConfig(BaseModel):
    """Advanced configuration."""

    timeout_seconds: int = Field(
        default=30,
        ge=5,
        le=300,
        description="Request timeout in seconds",
    )
    retry_count: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Number of retry attempts",
    )
    retry_delay_seconds: float = Field(
        default=1.0,
        ge=0.1,
        le=30.0,
        description="Delay between retries",
    )
    disable_notification: bool = Field(
        default=False,
        description="Send messages silently",
    )


class TelegramConfig(BaseModel):
    """Main Telegram plugin configuration.

    Pydantic v2 BaseModel with:
    - Runtime validation
    - Type coercion
    - Field constraints
    - Environment variable support

    Example:
        config = TelegramConfig.model_validate(data)
        token = config.bot.get_token()
        chat_id = config.chat.get_chat_id()
    """

    bot: TelegramBotConfig = Field(
        default_factory=TelegramBotConfig,
        description="Bot configuration",
    )
    chat: TelegramChatConfig = Field(
        default_factory=TelegramChatConfig,
        description="Chat configuration",
    )
    notifications: dict[str, Any] = Field(
        default_factory=lambda: {
            "task": TelegramTaskNotifications(),
            "workflow": TelegramWorkflowNotifications(),
        },
        description="Notification preferences",
    )
    format: TelegramFormatConfig = Field(
        default_factory=TelegramFormatConfig,
        description="Message formatting options",
    )
    advanced: TelegramAdvancedConfig = Field(
        default_factory=TelegramAdvancedConfig,
        description="Advanced settings",
    )

    # Template directory
    template_dir: Path | None = Field(
        default=None,
        description="Custom template directory",
    )

    def get_template_dir(self) -> Path:
        """Get template directory (custom or default).

        Returns:
            Path to template directory.
        """
        if self.template_dir:
            return self.template_dir
        return Path.home() / ".dml-nexus" / "telegram" / "templates"

    def is_configured(self) -> bool:
        """Check if Telegram is properly configured.

        Returns:
            True if bot token and chat ID are available.
        """
        return self.bot.get_token() is not None and self.chat.get_chat_id() is not None

    def validate_credentials(self) -> tuple[bool, str | None]:
        """Validate Telegram credentials.

        Returns:
            Tuple of (is_valid, error_message).
        """
        token = self.bot.get_token()
        chat_id = self.chat.get_chat_id()

        if not token:
            return False, "Telegram bot token not configured"

        if not chat_id:
            return False, "Telegram chat ID not configured"

        # Validate token format (should be like: 123456789:ABCdefGHIjklMNOpqrsTUVwxyz)
        if ":" not in token:
            return False, "Invalid bot token format"

        return True, None

    @field_validator("notifications")
    @classmethod
    def validate_notifications(
        cls,
        v: dict[str, Any],
    ) -> dict[str, Any]:
        """Validate notifications configuration."""
        if "task" not in v:
            v["task"] = TelegramTaskNotifications()
        if "workflow" not in v:
            v["workflow"] = TelegramWorkflowNotifications()

        # Convert dicts to proper objects if needed
        if isinstance(v["task"], dict):
            v["task"] = TelegramTaskNotifications(**v["task"])
        if isinstance(v["workflow"], dict):
            v["workflow"] = TelegramWorkflowNotifications(**v["workflow"])

        return v

    model_config = {
        "extra": "ignore",
        "validate_assignment": True,
        "env_prefix": "DML_NEXUS_TELEGRAM_",
    }


__all__ = ["TelegramConfig"]
