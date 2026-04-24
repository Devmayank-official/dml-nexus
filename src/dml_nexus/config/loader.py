"""Configuration loader with layered priority.

Pydantic v2 integration:
- Validates config against schema
- Type coercion from strings
- Field constraints enforcement
- JSON Schema generation

Priority (highest to lowest):
1. CLI flags
2. Environment variables
3. User config file
4. Defaults
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dml_nexus.config.defaults import (
    AI_DEFAULTS,
    DEFAULT_LOG_LEVEL_ENUM,
    ENCRYPTION_DEFAULTS,
    NOTIFICATION_DEFAULTS,
    OUTPUT_DEFAULTS,
    PLUGIN_DEFAULTS,
    TASK_DEFAULTS,
    WORKFLOW_DEFAULTS,
)
from dml_nexus.config.schema import AIProvider, AppConfig, LogLevel, OutputFormat
from dml_nexus.config.template import render_config_templates
from dml_nexus.constants.app import APP_NAME, VERSION
from dml_nexus.exceptions.config import ConfigLoadError, ValidationError


def get_base_dir() -> Path:
    """Get custom base directory for DML Nexus: High-Performance Workflow Orchestration Engine.

    Returns:
        Path to base directory.
    """
    env_base = os.getenv("DML_NEXUS_BASE_DIR")
    if env_base:
        return Path(env_base)

    home = Path.home()
    base = home / "DML Labs" / "DML Nexus"
    return base


class ConfigLoader:
    """Load configuration with layered priority.

    Priority (highest to lowest):
    1. CLI flags
    2. Environment variables
    3. User config file
    4. Defaults
    """

    def __init__(self) -> None:
        """Initialize ConfigLoader."""
        self._base_dir: Path | None = None
        self._config_dir: Path | None = None
        self._data_dir: Path | None = None
        self._log_dir: Path | None = None
        self._cache_dir: Path | None = None

    @property
    def base_dir(self) -> Path:
        """Get base directory."""
        if self._base_dir is None:
            self._base_dir = get_base_dir()
        return self._base_dir

    @property
    def config_dir(self) -> Path:
        """Get configuration directory."""
        if self._config_dir is None:
            env_config = os.getenv("DML_NEXUS_CONFIG_DIR")
            if env_config:
                self._config_dir = Path(env_config)
            else:
                self._config_dir = self.base_dir / "config"
        return self._config_dir

    @property
    def data_dir(self) -> Path:
        """Get data directory."""
        if self._data_dir is None:
            env_data = os.getenv("DML_NEXUS_DATA_DIR")
            if env_data:
                self._data_dir = Path(env_data)
            else:
                self._data_dir = self.base_dir / "data"
        return self._data_dir

    @property
    def log_dir(self) -> Path:
        """Get log directory."""
        if self._log_dir is None:
            env_log = os.getenv("DML_NEXUS_LOG_DIR")
            if env_log:
                self._log_dir = Path(env_log)
            else:
                self._log_dir = self.base_dir / "logs"
        return self._log_dir

    @property
    def cache_dir(self) -> Path:
        """Get cache directory."""
        if self._cache_dir is None:
            self._cache_dir = self.base_dir / "cache"
        return self._cache_dir

    def ensure_dirs(self) -> None:
        """Ensure all required directories exist."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def get_config_file_path(self) -> Path:
        """Get path to main config file."""
        return self.config_dir / "config.json"

    def load_from_file(self) -> dict[str, Any]:
        """Load configuration from file."""
        config_path = self.get_config_file_path()

        if not config_path.exists():
            return {}

        try:
            with open(config_path, encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigLoadError(
                f"Invalid JSON in config file: {e}",
                path=str(config_path),
            )

    def load_from_env(self) -> dict[str, Any]:
        """Load configuration from environment variables.

        Returns:
            Dictionary of configuration values from environment.
        """
        env_config: dict[str, Any] = {}

        env_mappings = {
            "DML_NEXUS_ENV": ("app_env", str),
            "DML_NEXUS_LOG_LEVEL": ("log_level", lambda x: LogLevel(x.lower())),
            "DML_NEXUS_ACTIVE_PROFILE": ("active_profile", str),
            "DML_NEXUS_AI_PROVIDER": ("ai_provider", lambda x: AIProvider(x.lower())),
            "DML_NEXUS_AI_MODEL": ("ai_model", str),
            "DML_NEXUS_DAEMON_MODE": ("daemon_mode", lambda x: x.lower() == "true"),
            "DML_NEXUS_WATCH_MODE": ("watch_mode", lambda x: x.lower() == "true"),
            "DML_NEXUS_METRICS_ENABLED": ("metrics_enabled", lambda x: x.lower() == "true"),
            "DML_NEXUS_AUDIT_LOG_ENABLED": ("audit_log_enabled", lambda x: x.lower() == "true"),
            # Notification env vars
            "DML_NEXUS_NOTIFICATIONS_ENABLED": ("notifications_enabled", lambda x: x.lower() == "true"),
            "DML_NEXUS_NOTIFICATIONS_ON_TASK_SUCCESS": ("notifications_on_task_success", lambda x: x.lower() == "true"),
            "DML_NEXUS_NOTIFICATIONS_ON_TASK_FAILURE": ("notifications_on_task_failure", lambda x: x.lower() == "true"),
            "DML_NEXUS_NOTIFICATIONS_ON_WORKFLOW_SUCCESS": ("notifications_on_workflow_success", lambda x: x.lower() == "true"),
            "DML_NEXUS_NOTIFICATIONS_ON_WORKFLOW_FAILURE": ("notifications_on_workflow_failure", lambda x: x.lower() == "true"),
            "DML_NEXUS_NOTIFICATIONS_CHANNEL": ("notifications_channel", str),
        }

        for env_var, (config_key, converter) in env_mappings.items():
            value = os.getenv(env_var)
            if value:
                try:
                    env_config[config_key] = converter(value)
                except (ValueError, KeyError):
                    pass

        # Telegram credentials from env (special handling for nested config)
        telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
        telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID")

        if telegram_token or telegram_chat_id:
            env_config["notifications_telegram"] = {
                "bot_token": telegram_token,
                "chat_id": telegram_chat_id,
            }

        return env_config

    def load(self, cli_overrides: dict[str, Any] | None = None) -> AppConfig:
        """Load configuration with all layers.

        Args:
            cli_overrides: Optional CLI flag overrides.

        Returns:
            Validated AppConfig instance.

        Raises:
            ValidationError: If configuration fails validation.
        """
        # Build config dict from all layers
        config_dict = {
            "app_name": APP_NAME,
            "version": VERSION,
            "log_level": DEFAULT_LOG_LEVEL_ENUM.value.lower(),  # Lowercase for Pydantic
            "config_dir": str(self.config_dir) if self.config_dir else None,
            "data_dir": str(self.data_dir) if self.data_dir else None,
            "log_dir": str(self.log_dir) if self.log_dir else None,
            "encryption": ENCRYPTION_DEFAULTS.model_dump(),
            "ai": AI_DEFAULTS.model_dump(),
            "task": TASK_DEFAULTS.model_dump(),
            "plugin": PLUGIN_DEFAULTS.model_dump(),
            "workflow": WORKFLOW_DEFAULTS.model_dump(),
            "output": OUTPUT_DEFAULTS.model_dump(),
            "notifications": NOTIFICATION_DEFAULTS.model_dump(),
        }

        # Apply file config
        file_config = self.load_from_file()
        self._merge_file_config(config_dict, file_config)

        # Apply env config
        env_config = self.load_from_env()
        self._merge_env_config(config_dict, env_config)

        # Apply CLI overrides
        if cli_overrides:
            self._merge_cli_overrides(config_dict, cli_overrides)

        # Render templates in config values
        config_dict = render_config_templates(config_dict)

        # Validate and create AppConfig with Pydantic
        try:
            config = AppConfig.model_validate(config_dict)
            return config
        except Exception as e:
            raise ValidationError(
                f"Configuration validation failed: {e}",
                error_code="E301",
                details={"config": config_dict},
            ) from e

    def _merge_file_config(
        self,
        config_dict: dict[str, Any],
        file_config: dict[str, Any],
    ) -> None:
        """Merge file-based configuration.

        Args:
            config_dict: Configuration dictionary to update.
            file_config: File-derived configuration.
        """
        if "log_level" in file_config:
            config_dict["log_level"] = file_config["log_level"].lower()

        if "active_profile" in file_config:
            config_dict["active_profile"] = file_config["active_profile"]

        if "ai" in file_config:
            if "provider" in file_config["ai"]:
                config_dict["ai"]["provider"] = file_config["ai"]["provider"].lower()
            if "model" in file_config["ai"]:
                config_dict["ai"]["model"] = file_config["ai"]["model"]
            if "api_key" in file_config["ai"]:
                config_dict["ai"]["api_key"] = file_config["ai"]["api_key"]

        if "output" in file_config:
            if "format" in file_config["output"]:
                config_dict["output"]["format"] = file_config["output"]["format"]
            if "quiet" in file_config["output"]:
                config_dict["output"]["quiet"] = file_config["output"]["quiet"]
            if "verbose" in file_config["output"]:
                config_dict["output"]["verbose"] = file_config["output"]["verbose"]
            if "no_color" in file_config["output"]:
                config_dict["output"]["no_color"] = file_config["output"]["no_color"]

        if "notifications" in file_config:
            config_dict["notifications"].update(file_config["notifications"])

    def _merge_env_config(
        self,
        config_dict: dict[str, Any],
        env_config: dict[str, Any],
    ) -> None:
        """Merge environment-based configuration.

        Args:
            config_dict: Configuration dictionary to update.
            env_config: Environment-derived configuration.
        """
        if "log_level" in env_config:
            config_dict["log_level"] = env_config["log_level"]

        if "active_profile" in env_config:
            config_dict["active_profile"] = env_config["active_profile"]

        if "ai_provider" in env_config:
            config_dict["ai"]["provider"] = env_config["ai_provider"]

        if "ai_model" in env_config:
            config_dict["ai"]["model"] = env_config["ai_model"]

        if "daemon_mode" in env_config:
            config_dict["daemon_mode"] = env_config["daemon_mode"]

        if "watch_mode" in env_config:
            config_dict["watch_mode"] = env_config["watch_mode"]

        if "metrics_enabled" in env_config:
            config_dict["metrics_enabled"] = env_config["metrics_enabled"]

        if "audit_log_enabled" in env_config:
            config_dict["audit_log_enabled"] = env_config["audit_log_enabled"]

        # Notification config from env
        if "notifications_enabled" in env_config:
            config_dict["notifications"]["enabled"] = env_config["notifications_enabled"]
        if "notifications_on_task_success" in env_config:
            config_dict["notifications"]["on_task_success"] = env_config["notifications_on_task_success"]
        if "notifications_on_task_failure" in env_config:
            config_dict["notifications"]["on_task_failure"] = env_config["notifications_on_task_failure"]
        if "notifications_on_workflow_success" in env_config:
            config_dict["notifications"]["on_workflow_success"] = env_config["notifications_on_workflow_success"]
        if "notifications_on_workflow_failure" in env_config:
            config_dict["notifications"]["on_workflow_failure"] = env_config["notifications_on_workflow_failure"]
        if "notifications_channel" in env_config:
            config_dict["notifications"]["channel"] = env_config["notifications_channel"]

        # Telegram credentials
        if "notifications_telegram" in env_config:
            telegram_cfg = env_config["notifications_telegram"]
            if "bot_token" in telegram_cfg:
                config_dict["notifications"]["telegram_bot_token"] = telegram_cfg["bot_token"]
            if "chat_id" in telegram_cfg:
                config_dict["notifications"]["telegram_chat_id"] = telegram_cfg["chat_id"]

    def _merge_cli_overrides(
        self,
        config_dict: dict[str, Any],
        cli_overrides: dict[str, Any],
    ) -> None:
        """Merge CLI flag overrides.

        Args:
            config_dict: Configuration dictionary to update.
            cli_overrides: CLI-derived overrides.
        """
        if "log_level" in cli_overrides:
            config_dict["log_level"] = cli_overrides["log_level"]

        if "quiet" in cli_overrides:
            config_dict["output"]["quiet"] = cli_overrides["quiet"]

        if "verbose" in cli_overrides:
            config_dict["output"]["verbose"] = cli_overrides["verbose"]

        if "no_color" in cli_overrides:
            config_dict["output"]["no_color"] = cli_overrides["no_color"]

        if "output_format" in cli_overrides:
            config_dict["output"]["format"] = cli_overrides["output_format"]

        if "active_profile" in cli_overrides:
            config_dict["active_profile"] = cli_overrides["active_profile"]
        """Save configuration to file."""
        self.ensure_dirs()
        config_path = self.get_config_file_path()

        try:
            config_dict = {
                "log_level": config.log_level.value,
                "active_profile": config.active_profile,
                "ai": {
                    "provider": config.ai.provider.value,
                    "model": config.ai.model,
                },
                "output": {
                    "format": config.output.format.value,
                    "quiet": config.output.quiet,
                    "verbose": config.output.verbose,
                    "no_color": config.output.no_color,
                },
                "daemon_mode": config.daemon_mode,
                "metrics_enabled": config.metrics_enabled,
                "audit_log_enabled": config.audit_log_enabled,
            }

            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config_dict, f, indent=2)
        except OSError as e:
            raise ConfigLoadError(
                f"Failed to save config: {e}",
                path=str(config_path),
            )
