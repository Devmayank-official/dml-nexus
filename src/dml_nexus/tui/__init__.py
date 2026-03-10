"""TUI package."""

from dml_nexus.tui.panels import (
    create_error_panel,
    create_help_panel,
    create_info_panel,
    create_status_panel,
)
from dml_nexus.tui.progress import (
    ProgressContext,
    create_progress,
    create_spinner,
)
from dml_nexus.tui.prompts import (
    prompt_choice,
    prompt_confirm,
    prompt_input,
    prompt_multiple_choice,
    prompt_secret,
    prompt_text,
)
from dml_nexus.tui.tables import (
    create_key_value_table,
    create_plugin_table,
    create_profile_table,
    create_table,
    create_task_table,
    create_workflow_table,
)
from dml_nexus.tui.themes import DML_NEXUS_THEME

__all__ = [
    # Theme
    "DML_NEXUS_THEME",
    # Panels
    "create_status_panel",
    "create_info_panel",
    "create_error_panel",
    "create_help_panel",
    # Tables
    "create_table",
    "create_key_value_table",
    "create_task_table",
    "create_profile_table",
    "create_plugin_table",
    "create_workflow_table",
    # Progress
    "create_progress",
    "create_spinner",
    "ProgressContext",
    # Prompts
    "prompt_text",
    "prompt_confirm",
    "prompt_choice",
    "prompt_multiple_choice",
    "prompt_input",
    "prompt_secret",
]
