"""CLI tests."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from dml_nexus.cli.app import cli
from dml_nexus.cli.commands.task import task_cmd
from dml_nexus.cli.commands.workflow import workflow_cmd
from dml_nexus.cli.commands.profile import profile_cmd


class TestCLI:
    """Tests for main CLI."""

    def test_cli_version(self) -> None:
        """Test CLI version command."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])

        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_cli_help(self) -> None:
        """Test CLI help command."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])

        assert result.exit_code == 0
        assert "DML Nexus" in result.output
        assert "init" in result.output
        assert "task" in result.output
        assert "workflow" in result.output

    def test_cli_verbose(self) -> None:
        """Test CLI verbose flag."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--verbose", "--help"])

        assert result.exit_code == 0


class TestInitCommand:
    """Tests for init command."""

    def test_init_basic(self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test basic initialization."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(cli, ["init"])

        assert result.exit_code == 0
        assert (temp_dir / ".dml-nexus.json").exists()

    def test_init_force(self, temp_dir: Path) -> None:
        """Test forced reinitialization."""
        import os
        os.chdir(temp_dir)

        # Create existing config
        config_file = temp_dir / ".dml-nexus.json"
        config_file.write_text("{}")

        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--force"])

        assert result.exit_code == 0

    def test_init_minimal(self, temp_dir: Path) -> None:
        """Test minimal initialization."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--minimal"])

        assert result.exit_code == 0


class TestTaskCommands:
    """Tests for task commands."""

    def test_task_add(self, temp_db: Any, temp_dir: Path) -> None:
        """Test adding a task."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["task", "add", "test", "--cmd", "echo test"],
        )

        assert result.exit_code == 0
        # Task is either added or updated (both are success cases)
        assert "added" in result.output.lower() or "updated" in result.output.lower()

    def test_task_list_empty(self, temp_db: Any, temp_dir: Path) -> None:
        """Test listing tasks when empty."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(cli, ["task", "list"])

        assert result.exit_code == 0

    def test_task_run(self, temp_db: Any, temp_dir: Path, sample_task: Any) -> None:
        """Test running a task."""
        import os
        os.chdir(temp_dir)

        # First add the task
        runner = CliRunner()
        runner.invoke(cli, ["task", "add", "test", "--cmd", "echo hello"])

        # Then run it
        result = runner.invoke(cli, ["task", "run", "test"])

        assert result.exit_code == 0


class TestProfileCommands:
    """Tests for profile commands."""

    def test_profile_create(self, temp_db: Any, temp_dir: Path) -> None:
        """Test creating a profile."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["profile", "create", "test", "--type", "custom"],
        )

        assert result.exit_code == 0

    def test_profile_list(self, temp_db: Any, temp_dir: Path) -> None:
        """Test listing profiles."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(cli, ["profile", "list"])

        assert result.exit_code == 0

    def test_profile_switch(self, temp_db: Any, temp_dir: Path) -> None:
        """Test switching profile."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()

        # Create profile
        runner.invoke(cli, ["profile", "create", "dev", "--type", "development"])

        # Switch to it
        result = runner.invoke(cli, ["profile", "switch", "dev"])

        assert result.exit_code == 0


class TestWorkflowCommands:
    """Tests for workflow commands."""

    def test_workflow_create(self, temp_db: Any, temp_dir: Path, sample_yaml_file: Path) -> None:
        """Test creating a workflow."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["workflow", "create", str(sample_yaml_file)],
        )

        assert result.exit_code == 0

    def test_workflow_list(self, temp_db: Any, temp_dir: Path) -> None:
        """Test listing workflows."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(cli, ["workflow", "list"])

        assert result.exit_code == 0


class TestAICommands:
    """Tests for AI commands."""

    def test_ai_route(self) -> None:
        """Test AI route command."""
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["ai", "route", "optimize this workflow"],
        )

        assert result.exit_code == 0
        assert "AI Response" in result.output or "optimize" in result.output.lower()

    def test_ai_processors(self) -> None:
        """Test AI processors list."""
        runner = CliRunner()
        result = runner.invoke(cli, ["ai", "processors"])

        assert result.exit_code == 0
        assert "optimize" in result.output.lower()


class TestConfigCommands:
    """Tests for config commands."""

    def test_config_set_get(self, temp_db: Any, temp_dir: Path) -> None:
        """Test setting and getting config."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()

        # Set config
        result = runner.invoke(
            cli,
            ["config", "set", "test_key", "test_value"],
        )

        assert result.exit_code == 0

        # Get config
        result = runner.invoke(
            cli,
            ["config", "get", "test_key"],
        )

        assert result.exit_code == 0
        assert "test_value" in result.output

    def test_config_list(self, temp_db: Any, temp_dir: Path) -> None:
        """Test listing config."""
        import os
        os.chdir(temp_dir)

        runner = CliRunner()
        result = runner.invoke(cli, ["config", "list"])

        assert result.exit_code == 0


class TestSystemCommands:
    """Tests for system commands."""

    def test_system_doctor(self) -> None:
        """Test system doctor command."""
        runner = CliRunner()
        result = runner.invoke(cli, ["system", "doctor"])

        assert result.exit_code == 0
        assert "Python" in result.output or "check" in result.output.lower()

    def test_system_info(self) -> None:
        """Test system info command."""
        runner = CliRunner()
        result = runner.invoke(cli, ["system", "info"])

        assert result.exit_code == 0
        assert "Application" in result.output
