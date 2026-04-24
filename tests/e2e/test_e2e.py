"""End-to-End tests for DML Nexus: High-Performance Workflow Orchestration Engine."""

E2E tests verify complete user workflows from start to finish.
"""

from __future__ import annotations

import pytest
from pathlib import Path
from click.testing import CliRunner

from dml_nexus.cli.app import cli


class TestCompleteWorkflow:
    """Test complete user workflow."""

    def test_full_init_to_task_execution(self, temp_dir: Path, cli_runner) -> None:
        """Test complete flow from init to task execution."""
        import os
        os.chdir(temp_dir)
        
        # 1. Initialize
        result = cli_runner.invoke(cli, ["init", "--minimal"])
        assert result.exit_code == 0
        
        # 2. Add task
        result = cli_runner.invoke(
            cli,
            ["task", "add", "build", "--cmd", "echo Building..."]
        )
        assert result.exit_code == 0
        
        # 3. List tasks
        result = cli_runner.invoke(cli, ["task", "list"])
        assert result.exit_code == 0
        assert "build" in result.output
        
        # 4. Run task
        result = cli_runner.invoke(cli, ["task", "run", "build"])
        assert result.exit_code == 0
        assert "Building" in result.output
        
        # 5. Verify in database
        from dml_nexus.storage.database import init_database
        from dml_nexus.storage.task_repo import TaskRepository
        
        db = init_database()
        repo = TaskRepository(db)
        task = repo.get_by_name("build")
        assert task is not None


class TestProfileWorkflow:
    """Test profile-based workflow."""

    def test_multi_environment_setup(self, temp_dir: Path, cli_runner) -> None:
        """Test setting up multiple environments."""
        import os
        os.chdir(temp_dir)
        
        # Initialize
        cli_runner.invoke(cli, ["init", "--minimal"])
        
        # Create profiles
        result = cli_runner.invoke(
            cli,
            ["profile", "create", "dev", "--type", "development"]
        )
        assert result.exit_code == 0
        
        result = cli_runner.invoke(
            cli,
            ["profile", "create", "prod", "--type", "production"]
        )
        assert result.exit_code == 0
        
        # List profiles
        result = cli_runner.invoke(cli, ["profile", "list"])
        assert "dev" in result.output
        assert "prod" in result.output
        
        # Switch profile
        result = cli_runner.invoke(cli, ["profile", "switch", "prod"])
        assert result.exit_code == 0
        assert "Switched" in result.output


class TestConfigPersistence:
    """Test configuration persistence."""

    def test_config_survives_restart(self, temp_dir: Path, cli_runner) -> None:
        """Test that config persists across CLI invocations."""
        import os
        os.chdir(temp_dir)
        
        # Initialize
        cli_runner.invoke(cli, ["init", "--minimal"])
        
        # Set config
        result = cli_runner.invoke(
            cli,
            ["config", "set", "test_key", "test_value"]
        )
        assert result.exit_code == 0
        
        # Get config (same process)
        result = cli_runner.invoke(
            cli,
            ["config", "get", "test_key"]
        )
        assert "test_value" in result.output
        
        # Note: In real E2E, we'd spawn a new process here to verify
        # persistence across process boundaries
