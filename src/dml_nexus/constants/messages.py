"""User-facing message constants."""

from __future__ import annotations

# Success messages
MSG_TASK_ADDED: str = "Task '{name}' added successfully"
MSG_TASK_REMOVED: str = "Task '{name}' removed successfully"
MSG_TASK_RUN_COMPLETED: str = "Task '{name}' completed successfully"
MSG_WORKFLOW_CREATED: str = "Workflow '{name}' created successfully"
MSG_WORKFLOW_RUN_COMPLETED: str = "Workflow '{name}' completed successfully"
MSG_PROFILE_CREATED: str = "Profile '{name}' created successfully"
MSG_PROFILE_SWITCHED: str = "Switched to profile '{name}'"
MSG_PLUGIN_INSTALLED: str = "Plugin '{name}' installed successfully"
MSG_CONFIG_UPDATED: str = "Configuration updated successfully"
MSG_INIT_COMPLETED: str = "DML Nexus High-Performance Engine initialized successfully"

# Error messages
MSG_TASK_NOT_FOUND: str = "Task '{name}' not found"
MSG_WORKFLOW_NOT_FOUND: str = "Workflow '{name}' not found"
MSG_PROFILE_NOT_FOUND: str = "Profile '{name}' not found"
MSG_PLUGIN_NOT_FOUND: str = "Plugin '{name}' not found"
MSG_CONFIG_NOT_FOUND: str = "Configuration not found"
MSG_INVALID_YAML: str = "Invalid YAML syntax: {error}"
MSG_INVALID_JSON: str = "Invalid JSON syntax: {error}"
MSG_CORRUPTED_WORKFLOW: str = "Corrupted workflow file: {path}"
MSG_MISSING_PLUGIN: str = "Required plugin '{name}' is missing"
MSG_PERMISSION_DENIED: str = "Permission denied: {resource}"
MSG_NETWORK_ERROR: str = "Network error: {error}"
MSG_TIMEOUT_ERROR: str = "Operation timed out after {seconds} seconds"
MSG_INTERRUPTED: str = "Operation interrupted by user"
MSG_ENCRYPTION_ERROR: str = "Encryption/decryption error: {error}"
MSG_SECRET_ROTATION_FAILED: str = "Secret rotation failed: {error}"

# Warning messages
WARN_DEPRECATED: str = "Warning: '{name}' is deprecated and will be removed in {version}"
WARN_SLOW_OPERATION: str = "Warning: Operation took {seconds} seconds"
WARN_LOW_MEMORY: str = "Warning: Low memory detected ({mb} MB available)"
WARN_DISK_SPACE: str = "Warning: Low disk space ({gb} GB available)"

# Info messages
INFO_STARTING: str = "Starting {name}..."
INFO_PROCESSING: str = "Processing {item}..."
INFO_LOADING: str = "Loading {resource}..."
INFO_SAVING: str = "Saving {resource}..."
INFO_WAITING: str = "Waiting for {resource}..."
INFO_RETRYING: str = "Retrying {operation} (attempt {current}/{max})..."

# Prompt messages
PROMPT_CONFIRM: str = "Are you sure you want to proceed?"
PROMPT_CONFIRM_DESTRUCTIVE: str = "This action is destructive. Continue?"
PROMPT_PROFILE_NAME: str = "Enter profile name"
PROMPT_TASK_NAME: str = "Enter task name"
PROMPT_TASK_COMMAND: str = "Enter task command"
PROMPT_WORKFLOW_NAME: str = "Enter workflow name"
PROMPT_OVERWRITE: str = "File exists. Overwrite?"

# Help messages
HELP_INIT: str = "Initialize DML Nexus in the current directory"
HELP_PROFILE_CREATE: str = "Create a new environment profile"
HELP_PROFILE_SWITCH: str = "Switch to a different profile"
HELP_PROFILE_LIST: str = "List all available profiles"
HELP_TASK_ADD: str = "Add a new task to the task registry"
HELP_TASK_RUN: str = "Run a registered task"
HELP_TASK_LIST: str = "List all registered tasks"
HELP_WORKFLOW_CREATE: str = "Create a new workflow from YAML/JSON"
HELP_WORKFLOW_RUN: str = "Execute a workflow"
HELP_WORKFLOW_LIST: str = "List all workflows"
HELP_PLUGIN_INSTALL: str = "Install a plugin"
HELP_PLUGIN_LIST: str = "List installed plugins"
HELP_AI_ROUTE: str = "Route a prompt to AI processors (mock)"
HELP_CONFIG_SET: str = "Set a configuration value"
HELP_CONFIG_GET: str = "Get a configuration value"
HELP_CONFIG_LIST: str = "List all configuration values"
