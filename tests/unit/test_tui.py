"""Unit tests for TUI modules."""

from __future__ import annotations

import pytest

from dml_nexus.tui.panels import create_status_panel, create_info_panel, create_error_panel, create_help_panel
from dml_nexus.tui.tables import create_table, create_key_value_table, create_task_table, create_profile_table, create_plugin_table, create_workflow_table
from dml_nexus.tui.progress import create_progress, ProgressContext
from dml_nexus.tui.prompts import prompt_text, prompt_confirm
from dml_nexus.tui.themes import DML_NEXUS_THEME


class TestPanels:
    """Test panel functions."""

    def test_create_status_panel(self) -> None:
        """Test creating status panel."""
        panel = create_status_panel("Title", "Message")
        assert panel is not None

    def test_create_status_panel_success(self) -> None:
        """Test creating success status panel."""
        panel = create_status_panel("Title", "Message", status="success")
        assert panel is not None

    def test_create_status_panel_error(self) -> None:
        """Test creating error status panel."""
        panel = create_status_panel("Title", "Message", status="error")
        assert panel is not None

    def test_create_status_panel_warning(self) -> None:
        """Test creating warning status panel."""
        panel = create_status_panel("Title", "Message", status="warning")
        assert panel is not None

    def test_create_info_panel(self) -> None:
        """Test creating info panel."""
        panel = create_info_panel("Title", "Content")
        assert panel is not None

    def test_create_error_panel(self) -> None:
        """Test creating error panel."""
        panel = create_error_panel("Title", "Error message")
        assert panel is not None

    def test_create_error_panel_with_details(self) -> None:
        """Test creating error panel with details."""
        panel = create_error_panel("Title", "Error message", details={"key": "value"})
        assert panel is not None

    def test_create_help_panel(self) -> None:
        """Test creating help panel."""
        panel = create_help_panel("Title", "Description")
        assert panel is not None

    def test_create_help_panel_with_usage(self) -> None:
        """Test creating help panel with usage."""
        panel = create_help_panel("Title", "Description", usage="dml-nexus test")
        assert panel is not None

    def test_create_help_panel_with_examples(self) -> None:
        """Test creating help panel with examples."""
        panel = create_help_panel(
            "Title",
            "Description",
            examples=["Example 1", "Example 2"]
        )
        assert panel is not None


class TestTables:
    """Test table functions."""

    def test_create_table(self) -> None:
        """Test creating table."""
        table = create_table("Title")
        assert table is not None

    def test_create_table_with_columns(self) -> None:
        """Test creating table with columns."""
        columns = [
            ("Name", {"style": "bold"}),
            ("Value", {"style": "white"}),
        ]
        table = create_table("Title", columns=columns)
        assert table is not None

    def test_create_key_value_table(self) -> None:
        """Test creating key-value table."""
        data = {"key1": "value1", "key2": "value2"}
        table = create_key_value_table(data, "Title")
        assert table is not None

    def test_create_task_table(self) -> None:
        """Test creating task table."""
        tasks = [
            {"name": "task1", "command": "echo test", "status": "success", "last_run": "2024-01-01"},
            {"name": "task2", "command": "echo test2", "status": "pending", "last_run": "Never"},
        ]
        table = create_task_table(tasks, "Tasks")
        assert table is not None

    def test_create_profile_table(self) -> None:
        """Test creating profile table."""
        profiles = [
            {"name": "default", "created_at": "2024-01-01", "variables": {}},
            {"name": "prod", "created_at": "2024-01-02", "variables": {"ENV": "prod"}},
        ]
        table = create_profile_table(profiles, "default", "Profiles")
        assert table is not None

    def test_create_plugin_table(self) -> None:
        """Test creating plugin table."""
        plugins = [
            {"name": "plugin1", "version": "1.0.0", "enabled": True, "description": "Test plugin"},
            {"name": "plugin2", "version": "2.0.0", "enabled": False, "description": "Test plugin 2"},
        ]
        table = create_plugin_table(plugins, "Plugins")
        assert table is not None

    def test_create_workflow_table(self) -> None:
        """Test creating workflow table."""
        workflows = [
            {"name": "workflow1", "steps_count": 3, "status": "success", "last_run": "2024-01-01"},
            {"name": "workflow2", "steps_count": 5, "status": "pending", "last_run": "Never"},
        ]
        table = create_workflow_table(workflows, "Workflows")
        assert table is not None


class TestProgress:
    """Test progress functions."""

    def test_create_progress(self) -> None:
        """Test creating progress."""
        progress = create_progress("Processing...")
        assert progress is not None

    def test_create_progress_no_time_remaining(self) -> None:
        """Test creating progress without time remaining."""
        progress = create_progress("Processing...", show_time_remaining=False)
        assert progress is not None

    def test_create_progress_no_time_elapsed(self) -> None:
        """Test creating progress without time elapsed."""
        progress = create_progress("Processing...", show_time_elapsed=False)
        assert progress is not None

    def test_progress_context(self) -> None:
        """Test progress context."""
        context = ProgressContext("Processing...", total=100)
        assert context is not None


class TestPrompts:
    """Test prompt functions."""

    def test_prompt_text(self) -> None:
        """Test text prompt function exists."""
        assert prompt_text is not None

    def test_prompt_confirm(self) -> None:
        """Test confirm prompt function exists."""
        assert prompt_confirm is not None


class TestThemes:
    """Test themes."""

    def test_theme_exists(self) -> None:
        """Test that theme exists."""
        from rich.theme import Theme
        assert DML_NEXUS_THEME is not None
        assert isinstance(DML_NEXUS_THEME, Theme)

    def test_theme_has_colors(self) -> None:
        """Test theme has color definitions."""
        # Theme object should have styles defined
        assert hasattr(DML_NEXUS_THEME, '_styles') or hasattr(DML_NEXUS_THEME, 'styles')
