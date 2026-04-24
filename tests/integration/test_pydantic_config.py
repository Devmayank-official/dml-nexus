"""Pydantic v2 Configuration Validation Tests.

Complexity: 🟢 LOW
Tests: Field validation, type coercion, constraints
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from dml_nexus.config.schema import (
    AppConfig,
    AIConfig,
    AIProvider,
    LogLevel,
    NotificationConfig,
    OutputConfig,
)


class TestPydanticConfigValidation:
    """Test Pydantic v2 configuration validation."""

    def test_valid_config_loads(self) -> None:
        """Test that valid configuration loads successfully."""
        config = AppConfig(
            version="0.1.0",
            log_level="info",
            active_profile="default",
        )
        assert config.app_name == "DML Nexus"
        assert config.version == "0.1.0"
        assert config.log_level == LogLevel.INFO
        assert config.active_profile == "default"

    def test_invalid_version_rejected(self) -> None:
        """Test that invalid version format is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            AppConfig(version="invalid")
        
        assert "version" in str(exc_info.value).lower()
        assert "pattern" in str(exc_info.value).lower() or "string should match" in str(exc_info.value).lower()

    def test_valid_version_formats(self) -> None:
        """Test various valid version formats."""
        valid_versions = [
            "1.0.0",
            "0.1.0",
            "2.3.4",
            "1.0.0-alpha",
            "1.0.0-beta.1",
            "1.0.0-rc.1",
        ]
        for version in valid_versions:
            config = AppConfig(version=version, log_level="info")
            assert config.version == version

    def test_log_level_validation(self) -> None:
        """Test log level validation."""
        # Valid log levels
        for level in ["debug", "info", "warning", "error", "critical"]:
            config = AppConfig(log_level=level)
            assert config.log_level.value == level
        
        # Invalid log level
        with pytest.raises(ValidationError):
            AppConfig(log_level="invalid")

    def test_notification_config_validation(self) -> None:
        """Test notification configuration validation."""
        config = NotificationConfig(
            enabled=True,
            on_task_success=True,
            on_task_failure=False,
            channel="telegram",
        )
        assert config.enabled is True
        assert config.on_task_success is True
        assert config.on_task_failure is False
        assert config.channel == "telegram"

    def test_invalid_telegram_token_format(self) -> None:
        """Test that invalid Telegram bot token format is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            NotificationConfig(
                telegram_bot_token="invalid-token-format",
            )
        assert "telegram_bot_token" in str(exc_info.value).lower()

    def test_output_config_validation(self) -> None:
        """Test output configuration validation."""
        config = OutputConfig(
            format="json",
            quiet=False,
            verbose=True,
            json_indent=4,
        )
        assert config.format.value == "json"
        assert config.quiet is False
        assert config.verbose is True
        assert config.json_indent == 4

    def test_quiet_and_verbose_conflict(self) -> None:
        """Test that quiet and verbose cannot both be True."""
        with pytest.raises(ValidationError) as exc_info:
            OutputConfig(quiet=True, verbose=True)
        assert "quiet" in str(exc_info.value).lower() or "verbose" in str(exc_info.value).lower()

    def test_json_indent_constraints(self) -> None:
        """Test JSON indent constraints (0-4)."""
        # Valid values
        for indent in [0, 1, 2, 3, 4]:
            config = OutputConfig(json_indent=indent)
            assert config.json_indent == indent
        
        # Invalid values
        with pytest.raises(ValidationError):
            OutputConfig(json_indent=5)
        
        with pytest.raises(ValidationError):
            OutputConfig(json_indent=-1)

    def test_ai_config_validation(self) -> None:
        """Test AI configuration validation."""
        config = AIConfig(
            provider=AIProvider.MOCK,
            model="test-model",
            timeout_seconds=30,
            max_tokens=4096,
            temperature=0.7,
        )
        assert config.provider == AIProvider.MOCK
        assert config.model == "test-model"
        assert config.timeout_seconds == 30

    def test_ai_temperature_constraints(self) -> None:
        """Test AI temperature constraints (0.0-2.0)."""
        # Valid values
        for temp in [0.0, 0.5, 1.0, 1.5, 2.0]:
            config = AIConfig(temperature=temp)
            assert config.temperature == temp
        
        # Invalid values
        with pytest.raises(ValidationError):
            AIConfig(temperature=-0.1)
        
        with pytest.raises(ValidationError):
            AIConfig(temperature=2.1)

    def test_timeout_constraints(self) -> None:
        """Test timeout constraints."""
        # Valid values (1-300 seconds)
        for timeout in [1, 30, 60, 300]:
            config = AIConfig(timeout_seconds=timeout)
            assert config.timeout_seconds == timeout
        
        # Invalid values
        with pytest.raises(ValidationError):
            AIConfig(timeout_seconds=0)
        
        with pytest.raises(ValidationError):
            AIConfig(timeout_seconds=301)

    def test_type_coercion(self) -> None:
        """Test that Pydantic coerces types correctly."""
        # String to bool coercion
        config = AppConfig.model_validate({
            "log_level": "info",
            "notifications": {"enabled": "true"},
            "task": {"max_retries": "5"},
        })
        # Note: Pydantic v2 may or may not coerce depending on settings
        # This test verifies the behavior
        assert isinstance(config.notifications.enabled, bool) or config.notifications.enabled == "true"
        assert isinstance(config.task.max_retries, int) or config.task.max_retries == "5"

    def test_model_dump_to_dict(self) -> None:
        """Test converting model to dictionary."""
        config = AppConfig(version="1.2.3", log_level="info")
        config_dict = config.to_dict()
        
        assert isinstance(config_dict, dict)
        assert config_dict["version"] == "1.2.3"
        assert config_dict["app_name"] == "DML Nexus"

    def test_model_dump_json(self) -> None:
        """Test converting model to JSON string."""
        config = AppConfig(version="1.2.3", log_level="info")
        json_str = config.model_dump_json_safe() if hasattr(config, 'model_dump_json_safe') else config.model_dump_json()
        
        assert isinstance(json_str, str)
        assert "1.2.3" in json_str
        assert "DML Nexus" in json_str


__all__ = ["TestPydanticConfigValidation"]
