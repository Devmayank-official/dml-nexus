"""Default configuration values."""

from dml_nexus.config.schema import (
    AIConfig,
    AIProvider,
    EncryptionConfig,
    LogLevel,
    NotificationConfig,
    OutputConfig,
    OutputFormat,
    PluginConfig,
    TaskConfig,
    WorkflowConfig,
)

# Encryption defaults
ENCRYPTION_DEFAULTS = EncryptionConfig(
    enabled=False,
    algorithm="AES-256-GCM",
    key_derivation="PBKDF2-SHA256",
    iterations=100000,
)

# AI defaults
AI_DEFAULTS = AIConfig(
    provider=AIProvider.MOCK,
    model="local-simulator",
    timeout_seconds=30,
    max_tokens=4096,
    temperature=0.7,
)

# Task defaults
TASK_DEFAULTS = TaskConfig(
    timeout_seconds=300,
    max_retries=3,
    retry_delay_seconds=1.0,
    parallel_limit=4,
)

# Plugin defaults
PLUGIN_DEFAULTS = PluginConfig(
    enabled=True,
    sandbox_enabled=True,
    auto_load=False,
)

# Workflow defaults
WORKFLOW_DEFAULTS = WorkflowConfig(
    env_injection=True,
    fail_fast=True,
    dry_run=False,
)

# Output defaults
OUTPUT_DEFAULTS = OutputConfig(
    format=OutputFormat.TABLE,
    quiet=False,
    verbose=False,
    no_color=False,
    json_indent=2,
)

# Notification defaults
NOTIFICATION_DEFAULTS = NotificationConfig(
    enabled=False,
    on_task_success=False,
    on_task_failure=True,
    on_workflow_success=False,
    on_workflow_failure=True,
    channel="telegram",
)

# Default log level (lowercase for Pydantic v2)
DEFAULT_LOG_LEVEL_ENUM = LogLevel.INFO

# Default profile name
DEFAULT_PROFILE_NAME = "default"
