"""Unit tests for CLI commands."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from dml_nexus.cli.app import cli
from dml_nexus.cli.commands.notify import notify_cmd
from dml_nexus.cli.commands.plugin import plugin_cmd


class TestNotifyCommands:
    """Test notify commands."""

    def test_notify_help(self) -> None:
        """Test notify help."""
        runner = CliRunner()
        result = runner.invoke(notify_cmd, ["--help"])
        assert result.exit_code == 0
        assert "Notification" in result.output or "notify" in result.output.lower()

    def test_notify_config_help(self) -> None:
        """Test notify config help."""
        runner = CliRunner()
        result = runner.invoke(notify_cmd, ["config", "--help"])
        assert result.exit_code == 0

    def test_notify_test_help(self) -> None:
        """Test notify test help."""
        runner = CliRunner()
        result = runner.invoke(notify_cmd, ["test", "--help"])
        assert result.exit_code == 0

    def test_notify_subscribe_help(self) -> None:
        """Test notify subscribe help."""
        runner = CliRunner()
        result = runner.invoke(notify_cmd, ["subscribe", "--help"])
        assert result.exit_code == 0

    def test_notify_unsubscribe_help(self) -> None:
        """Test notify unsubscribe help."""
        runner = CliRunner()
        result = runner.invoke(notify_cmd, ["unsubscribe", "--help"])
        assert result.exit_code == 0

    def test_notify_test_no_channel(self) -> None:
        """Test notify test without channel."""
        runner = CliRunner()
        result = runner.invoke(notify_cmd, ["test"])
        # Test should succeed (shows Telegram not configured or sends test)
        assert result.exit_code == 0


class TestPluginCommands:
    """Test plugin commands."""

    def test_plugin_help(self) -> None:
        """Test plugin help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["--help"])
        assert result.exit_code == 0
        assert "Plugin" in result.output or "plugin" in result.output.lower()

    def test_plugin_install_help(self) -> None:
        """Test plugin install help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["install", "--help"])
        assert result.exit_code == 0

    def test_plugin_uninstall_help(self) -> None:
        """Test plugin uninstall help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["uninstall", "--help"])
        assert result.exit_code == 0

    def test_plugin_list_help(self) -> None:
        """Test plugin list help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["list", "--help"])
        assert result.exit_code == 0

    def test_plugin_info_help(self) -> None:
        """Test plugin info help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["info", "--help"])
        assert result.exit_code == 0

    def test_plugin_enable_help(self) -> None:
        """Test plugin enable help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["enable", "--help"])
        assert result.exit_code == 0

    def test_plugin_disable_help(self) -> None:
        """Test plugin disable help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["disable", "--help"])
        assert result.exit_code == 0

    def test_plugin_discover_help(self) -> None:
        """Test plugin discover help."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["discover", "--help"])
        assert result.exit_code == 0

    def test_plugin_list_empty(self) -> None:
        """Test plugin list with no plugins."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["list"])
        assert result.exit_code == 0
        # Should show "no plugins" message or empty table


class TestMainCLI:
    """Test main CLI."""

    def test_main_help(self) -> None:
        """Test main help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "DML Nexus" in result.output or "dml-nexus" in result.output.lower()

    def test_main_version(self) -> None:
        """Test main version."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output or "version" in result.output.lower()

    def test_main_verbose(self) -> None:
        """Test main with verbose flag."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--verbose", "--help"])
        assert result.exit_code == 0

    def test_main_debug(self) -> None:
        """Test main with debug flag."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--debug", "--help"])
        assert result.exit_code == 0

    def test_main_output_format(self) -> None:
        """Test main with output format."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--output", "json", "--help"])
        assert result.exit_code == 0

    def test_main_profile(self) -> None:
        """Test main with profile."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--profile", "default", "--help"])
        assert result.exit_code == 0

    def test_main_no_color(self) -> None:
        """Test main with no-color flag."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--no-color", "--help"])
        assert result.exit_code == 0
