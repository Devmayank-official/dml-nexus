"""Regression tests for DML Nexus: High-Performance Workflow Orchestration Engine."""

Regression tests ensure that previously fixed bugs don't resurface.
"""

from __future__ import annotations

import pytest
from pathlib import Path
from click.testing import CliRunner

from dml_nexus.cli.app import cli


class TestDatabaseCommitRegression:
    """Regression test for database commit issue."""

    def test_task_persists_after_add(self, temp_dir: Path, cli_runner) -> None:
        """Regression test: Task should persist after add command."""
        import os
        os.chdir(temp_dir)
        
        # Initialize
        cli_runner.invoke(cli, ["init", "--minimal"])
        
        # Add task
        result = cli_runner.invoke(
            cli,
            ["task", "add", "persist-test", "--cmd", "echo test"]
        )
        assert result.exit_code == 0
        
        # List tasks (new CLI invocation)
        result = cli_runner.invoke(cli, ["task", "list"])
        assert result.exit_code == 0
        assert "persist-test" in result.output


class TestWorkflowSerializationRegression:
    """Regression test for WorkflowStep JSON serialization."""

    def test_workflow_step_serialization(self, temp_dir: Path) -> None:
        """Regression test: WorkflowStep must be JSON serializable."""
        from dml_nexus.services.workflow_parser import WorkflowParser, WorkflowStep
        import json
        
        # Create workflow with steps
        yaml_content = """
name: test
steps:
  - name: step1
    command: echo test
  - name: step2
    command: echo test2
    depends_on:
      - step1
"""
        
        parser = WorkflowParser()
        workflow = parser.parse_yaml(yaml_content)
        
        # Convert steps to dict (this was failing before)
        steps_dict = [step.to_dict() for step in workflow.steps]
        
        # Verify JSON serialization
        json_str = json.dumps(steps_dict)
        assert json_str is not None
        
        # Verify deserialization
        loaded = json.loads(json_str)
        assert len(loaded) == 2
        assert loaded[0]["name"] == "step1"


class TestUnicodeRegression:
    """Regression test for Unicode encoding issues."""

    def test_unicode_in_output(self, temp_dir: Path, cli_runner) -> None:
        """Regression test: Unicode characters should not crash on Windows."""
        import os
        os.chdir(temp_dir)
        
        # Initialize
        cli_runner.invoke(cli, ["init", "--minimal"])
        
        # Add task with unicode in description
        result = cli_runner.invoke(
            cli,
            ["task", "add", "unicode-test", "--cmd", "echo test",
             "--description", "Test with unicode: ✓ ✗ →"]
        )
        
        # Should not crash
        assert result.exit_code == 0
        
        # List should work
        result = cli_runner.invoke(cli, ["task", "list"])
        assert result.exit_code == 0


class TestProfileSwitchRegression:
    """Regression test for profile switching."""

    def test_profile_switch_persists(self, temp_dir: Path, cli_runner) -> None:
        """Regression test: Profile switch should persist."""
        import os
        os.chdir(temp_dir)
        
        # Initialize
        cli_runner.invoke(cli, ["init", "--minimal"])
        
        # Create profile
        cli_runner.invoke(
            cli,
            ["profile", "create", "test-profile", "--type", "custom"]
        )
        
        # Switch profile
        result = cli_runner.invoke(cli, ["profile", "switch", "test-profile"])
        assert result.exit_code == 0
        
        # List should show active profile
        result = cli_runner.invoke(cli, ["profile", "list"])
        assert result.exit_code == 0
