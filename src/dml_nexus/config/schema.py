"""Configuration schema using Pydantic v2.

Enterprise-grade configuration with:
- Runtime validation
- Type coercion
- JSON Schema generation
- Field constraints and validators

Usage:
    config = AppConfig.model_validate(data)
    config.model_validate_json(json_string)
    schema = AppConfig.model_json_schema()
"""

from __future__ import annotations

import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class OutputFormat(str, Enum):
    """Output format options."""

    TABLE = "table"
    JSON = "json"
    PLAIN = "plain"
    CSV = "csv"


class LogLevel(str, Enum):
    """Logging level options."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AIProvider(str, Enum):
    """AI provider options."""

    MOCK = "mock"
    OPENROUTER = "openrouter"
    GEMINI = "gemini"


class EncryptionConfig(BaseModel):
    """Encryption configuration."""

    enabled: bool = False
    algorithm: str = Field(
        default="AES-256-GCM",
        pattern=r"^(AES-256-GCM|ChaCha20-Poly1305)$",
        description="Encryption algorithm",
    )
    key_derivation: str = Field(
        default="PBKDF2-SHA256",
        pattern=r"^(PBKDF2-SHA256|scrypt|argon2)$",
        description="Key derivation function",
    )
    iterations: int = Field(
        default=100000,
        ge=10000,
        le=1000000,
        description="Key derivation iterations",
    )
    key_file: Path | None = None

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class AIConfig(BaseModel):
    """AI router configuration."""

    provider: AIProvider = AIProvider.MOCK
    model: str = Field(
        default="local-simulator",
        min_length=1,
        max_length=100,
        description="AI model name",
    )
    api_key: str | None = Field(
        default=None,
        min_length=1,
        max_length=500,
        description="API key for AI provider",
    )
    base_url: str | None = Field(
        default=None,
        max_length=500,
        description="Base URL for AI API",
    )
    timeout_seconds: int = Field(
        default=30,
        ge=1,
        le=300,
        description="Request timeout in seconds",
    )
    max_tokens: int = Field(
        default=4096,
        ge=1,
        le=128000,
        description="Maximum tokens in response",
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Response creativity (0.0=deterministic, 2.0=creative)",
    )

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v: str | None) -> str | None:
        """Validate API key format if provided."""
        if v and not re.match(r"^[a-zA-Z0-9_-]{20,500}$", v):
            raise ValueError("Invalid API key format")
        return v

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class TaskConfig(BaseModel):
    """Task execution configuration."""

    timeout_seconds: int = Field(
        default=300,
        ge=1,
        le=3600,
        description="Default task timeout in seconds",
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum retry attempts",
    )
    retry_delay_seconds: float = Field(
        default=1.0,
        ge=0.1,
        le=60.0,
        description="Delay between retries",
    )
    parallel_limit: int = Field(
        default=4,
        ge=1,
        le=16,
        description="Maximum parallel tasks",
    )
    shell: str | None = Field(
        default=None,
        description="Shell to use for command execution",
    )

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class PluginConfig(BaseModel):
    """Plugin system configuration."""

    enabled: bool = True
    sandbox_enabled: bool = True
    plugin_dir: Path | None = None
    auto_load: bool = False

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class ProfileConfig(BaseModel):
    """Profile configuration."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Profile name (alphanumeric, dash, underscore)",
    )
    environment: dict[str, str] = Field(
        default_factory=dict,
        description="Environment variables for profile",
    )
    variables: dict[str, Any] = Field(
        default_factory=dict,
        description="Profile variables",
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Profile creation timestamp",
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Profile last update timestamp",
    )

    @field_validator("environment", "variables")
    @classmethod
    def validate_dicts(cls, v: dict) -> dict:
        """Validate dictionary values."""
        for key, value in v.items():
            if not key or len(key) > 100:
                raise ValueError(f"Invalid key: {key}")
        return v

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class WorkflowConfig(BaseModel):
    """Workflow configuration."""

    working_dir: Path | None = None
    default_shell: str | None = None
    env_injection: bool = True
    fail_fast: bool = True
    dry_run: bool = False

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class OutputConfig(BaseModel):
    """Output configuration."""

    format: OutputFormat = OutputFormat.TABLE
    quiet: bool = False
    verbose: bool = False
    no_color: bool = False
    json_indent: int = Field(
        default=2,
        ge=0,
        le=4,
        description="JSON indentation level",
    )

    @model_validator(mode="after")
    def validate_quiet_verbose(self) -> OutputConfig:
        """Validate quiet and verbose are not both True."""
        if self.quiet and self.verbose:
            raise ValueError("Cannot set both quiet and verbose to True")
        return self

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class NotificationConfig(BaseModel):
    """Notification configuration."""

    enabled: bool = False
    on_task_success: bool = False
    on_task_failure: bool = True
    on_workflow_success: bool = False
    on_workflow_failure: bool = True
    channel: str = Field(
        default="telegram",
        pattern=r"^(telegram|console|discord|slack|email)$",
        description="Notification channel",
    )
    telegram_bot_token: str | None = Field(
        default=None,
        max_length=100,
        description="Telegram bot token",
    )
    telegram_chat_id: str | None = Field(
        default=None,
        max_length=50,
        description="Telegram chat ID",
    )

    @field_validator("telegram_bot_token")
    @classmethod
    def validate_bot_token(cls, v: str | None) -> str | None:
        """Validate Telegram bot token format."""
        if v and not re.match(r"^\d+:[a-zA-Z0-9_-]+$", v):
            raise ValueError("Invalid Telegram bot token format")
        return v

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
    )


class AppConfig(BaseSettings):
    """Main application configuration.

    Pydantic v2 BaseModel with:
    - Runtime validation
    - Type coercion
    - Field constraints
    - Custom validators
    - JSON Schema generation

    Example:
        config = AppConfig.model_validate(data)
        config = AppConfig.model_validate_json(json_string)
        schema = AppConfig.model_json_schema()
    """

    app_name: str = Field(
        default="DML Nexus: High-Performance Workflow Orchestration Engine",
        min_length=1,
        max_length=100,
        frozen=True,  # Cannot be changed after creation
    )
    version: str = Field(
        default="0.1.0",
        pattern=r"^\d+\.\d+\.\d+(-[a-zA-Z0-9.]+)?$",
        description="Semantic version",
        frozen=True,
    )
    log_level: LogLevel = LogLevel.INFO
    config_dir: Path | None = None
    data_dir: Path | None = None
    log_dir: Path | None = None
    active_profile: str = Field(
        default="default",
        min_length=1,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    encryption: EncryptionConfig = Field(default_factory=EncryptionConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    task: TaskConfig = Field(default_factory=TaskConfig)
    plugin: PluginConfig = Field(default_factory=PluginConfig)
    workflow: WorkflowConfig = Field(default_factory=WorkflowConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    notifications: NotificationConfig = Field(default_factory=NotificationConfig)
    daemon_mode: bool = False
    watch_mode: bool = False
    watch_interval_seconds: int = Field(
        default=5,
        ge=1,
        le=3600,
    )
    metrics_enabled: bool = True
    audit_log_enabled: bool = True

    @field_validator("config_dir", "data_dir", "log_dir")
    @classmethod
    def validate_directories(cls, v: Path | None) -> Path | None:
        """Validate directory paths."""
        if v is not None:
            # Convert to absolute path
            v = v.resolve()
            # Check if path is writable (if exists)
            if v.exists() and not v.is_dir():
                raise ValueError(f"Path exists but is not a directory: {v}")
        return v

    model_config = SettingsConfigDict(
        extra="ignore",
        validate_assignment=True,
        env_prefix="DML_NEXUS_",
    )

    def model_dump_json_safe(self) -> str:
        """Dump model to JSON string (safe for serialization).

        Returns:
            JSON string representation.
        """
        return self.model_dump_json(indent=2)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation.
        """
        return self.model_dump(mode="json")


__all__ = [
    "OutputFormat",
    "LogLevel",
    "AIProvider",
    "EncryptionConfig",
    "AIConfig",
    "TaskConfig",
    "PluginConfig",
    "ProfileConfig",
    "WorkflowConfig",
    "OutputConfig",
    "NotificationConfig",
    "AppConfig",
]
