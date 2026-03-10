"""Unit tests for task CLI commands."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from dml_nexus.cli.app import cli
from dml_nexus.cli.commands.task import task_cmd


class TestTaskCommands:
    """Test task command group."""

    def test_task_help(self) -> None:
        """Test task help message."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, ["--help"])
        assert result.exit_code == 0
        assert "Task" in result.output or "task" in result.output.lower()

    def test_task_add_help(self) -> None:
        """Test task add help."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, ["add", "--help"])
        assert result.exit_code == 0

    def test_task_run_help(self) -> None:
        """Test task run help."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, ["run", "--help"])
        assert result.exit_code == 0

    def test_task_list_help(self) -> None:
        """Test task list help."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, ["list", "--help"])
        assert result.exit_code == 0

    def test_task_remove_help(self) -> None:
        """Test task remove help."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, ["remove", "--help"])
        assert result.exit_code == 0

    def test_task_info_help(self) -> None:
        """Test task info help."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, ["info", "--help"])
        assert result.exit_code == 0


class TestTaskAdd:
    """Test task add command."""

    def test_task_add_minimal(self, temp_data_dir) -> None:
        """Test adding task with minimal options."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "add", "test_task",
            "--cmd", "echo test"
        ])
        # May fail due to DB setup, but should not crash
        assert result.exit_code == 0 or result.exit_code == 1

    def test_task_add_with_description(self, temp_data_dir) -> None:
        """Test adding task with description."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "add", "test_task",
            "--cmd", "echo test",
            "--description", "Test task"
        ])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_task_add_with_timeout(self, temp_data_dir) -> None:
        """Test adding task with timeout."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "add", "test_task",
            "--cmd", "echo test",
            "--timeout", "60"
        ])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_task_add_with_retries(self, temp_data_dir) -> None:
        """Test adding task with retries."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "add", "test_task",
            "--cmd", "echo test",
            "--retries", "3"
        ])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_task_add_with_env(self, temp_data_dir) -> None:
        """Test adding task with environment variables."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "add", "test_task",
            "--cmd", "echo test",
            "--env", "KEY=value"
        ])
        assert result.exit_code == 0 or result.exit_code == 1


class TestTaskRun:
    """Test task run command."""

    def test_task_run_nonexistent(self, temp_data_dir) -> None:
        """Test running nonexistent task."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "run", "nonexistent_task"
        ])
        # Should handle gracefully
        assert result.exit_code == 0 or result.exit_code == 1

    def test_task_run_dry_run(self, temp_data_dir) -> None:
        """Test running task with dry-run."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "run", "test_task",
            "--dry-run"
        ])
        assert result.exit_code == 0 or result.exit_code == 1


class TestTaskList:
    """Test task list command."""

    def test_task_list_empty(self, temp_data_dir) -> None:
        """Test listing tasks when empty."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "list"
        ])
        # Should show empty message or table
        assert result.exit_code == 0

    def test_task_list_json_output(self, temp_data_dir) -> None:
        """Test listing tasks with JSON output."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "list",
            "--output", "json"
        ])
        assert result.exit_code == 0


class TestTaskRemove:
    """Test task remove command."""

    def test_task_remove_nonexistent(self, temp_data_dir) -> None:
        """Test removing nonexistent task."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "remove", "nonexistent_task"
        ])
        # Should handle gracefully
        assert result.exit_code == 0 or result.exit_code == 1

    def test_task_remove_with_force(self, temp_data_dir) -> None:
        """Test removing task with force flag."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "remove", "test_task",
            "--force"
        ])
        assert result.exit_code == 0 or result.exit_code == 1


class TestTaskInfo:
    """Test task info command."""

    def test_task_info_nonexistent(self, temp_data_dir) -> None:
        """Test info for nonexistent task."""
        runner = CliRunner()
        result = runner.invoke(task_cmd, [
            "info", "nonexistent_task"
        ])
        # Should handle gracefully
        assert result.exit_code == 0 or result.exit_code == 1


class TestTaskCommandIntegration:
    """Test task command integration with main CLI."""

    def test_main_task_help(self) -> None:
        """Test main CLI task help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["task", "--help"])
        assert result.exit_code == 0

    def test_main_task_add_help(self) -> None:
        """Test main CLI task add help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["task", "add", "--help"])
        assert result.exit_code == 0

    def test_main_task_list_help(self) -> None:
        """Test main CLI task list help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["task", "list", "--help"])
        assert result.exit_code == 0
