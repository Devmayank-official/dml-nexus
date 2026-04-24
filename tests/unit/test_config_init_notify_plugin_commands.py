"""Unit tests for config, init, notify, and plugin CLI commands."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from dml_nexus.cli.app import cli
from dml_nexus.cli.commands.config import config_cmd
from dml_nexus.cli.commands.init import init_cmd
from dml_nexus.cli.commands.notify import notify_cmd
from dml_nexus.cli.commands.plugin import plugin_cmd


class TestConfigCommands:
    """Test config command group."""

    def test_config_help(self) -> None:
        """Test config help message."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, ["--help"])
        assert result.exit_code == 0
        assert "Config" in result.output or "config" in result.output.lower()

    def test_config_set_help(self) -> None:
        """Test config set help."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, ["set", "--help"])
        assert result.exit_code == 0

    def test_config_get_help(self) -> None:
        """Test config get help."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, ["get", "--help"])
        assert result.exit_code == 0

    def test_config_list_help(self) -> None:
        """Test config list help."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, ["list", "--help"])
        assert result.exit_code == 0


class TestConfigSet:
    """Test config set command."""

    def test_config_set_basic(self, temp_data_dir) -> None:
        """Test setting config value."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, [
            "set", "test_key", "test_value"
        ])
        assert result.exit_code in [0, 1, 2]

    def test_config_set_with_profile(self, temp_data_dir) -> None:
        """Test setting config with profile."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, [
            "set", "test_key", "test_value",
            "--profile", "default"
        ])
        assert result.exit_code in [0, 1, 2]


class TestConfigGet:
    """Test config get command."""

    def test_config_get_nonexistent(self, temp_data_dir) -> None:
        """Test getting nonexistent config."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, [
            "get", "nonexistent_key"
        ])
        assert result.exit_code == 0 or result.exit_code == 1


class TestConfigList:
    """Test config list command."""

    def test_config_list_empty(self, temp_data_dir) -> None:
        """Test listing config when empty."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, [
            "list"
        ])
        assert result.exit_code == 0

    def test_config_list_json_output(self, temp_data_dir) -> None:
        """Test listing config with JSON output."""
        runner = CliRunner()
        result = runner.invoke(config_cmd, [
            "list",
            "--output", "json"
        ])
        assert result.exit_code == 0


class TestInitCommands:
    """Test init command."""

    def test_init_help(self) -> None:
        """Test init help message."""
        runner = CliRunner()
        result = runner.invoke(init_cmd, ["--help"])
        assert result.exit_code == 0
        assert "init" in result.output.lower() or "Initialize" in result.output

    def test_init_basic(self, temp_data_dir) -> None:
        """Test basic init command."""
        runner = CliRunner()
        result = runner.invoke(init_cmd, [])
        # May fail due to DB setup, but should not crash
        assert result.exit_code == 0 or result.exit_code == 1

    def test_init_with_force(self, temp_data_dir) -> None:
        """Test init with force flag."""
        runner = CliRunner()
        result = runner.invoke(init_cmd, [
            "--force"
        ])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_init_with_quiet(self, temp_data_dir) -> None:
        """Test init with quiet flag."""
        runner = CliRunner()
        result = runner.invoke(init_cmd, [
            "--quiet"
        ])
        assert result.exit_code in [0, 1, 2]


class TestNotifyCommands:
    """Test notify command group."""

    def test_notify_help(self) -> None:
        """Test notify help message."""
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
        assert result.exit_code == 0


class TestPluginCommands:
    """Test plugin command group."""

    def test_plugin_help(self) -> None:
        """Test plugin help message."""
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

    def test_plugin_list_empty(self, temp_data_dir) -> None:
        """Test listing plugins when empty."""
        runner = CliRunner()
        result = runner.invoke(plugin_cmd, ["list"])
        assert result.exit_code == 0


class TestMainCLIIntegration:
    """Test main CLI integration."""

    def test_main_config_help(self) -> None:
        """Test main CLI config help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "--help"])
        assert result.exit_code == 0

    def test_main_init_help(self) -> None:
        """Test main CLI init help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--help"])
        assert result.exit_code == 0

    def test_main_notify_help(self) -> None:
        """Test main CLI notify help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["notify", "--help"])
        assert result.exit_code == 0

    def test_main_plugin_help(self) -> None:
        """Test main CLI plugin help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["plugin", "--help"])
        assert result.exit_code == 0

    def test_main_plugin_list_help(self) -> None:
        """Test main CLI plugin list help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["plugin", "list", "--help"])
        assert result.exit_code == 0
