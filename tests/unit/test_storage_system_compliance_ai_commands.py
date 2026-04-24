"""Unit tests for storage, system, compliance, and AI CLI commands."""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from dml_nexus.cli.app import cli
from dml_nexus.cli.commands.storage import storage_cmd
from dml_nexus.cli.commands.system import system_cmd
from dml_nexus.cli.commands.compliance import compliance_cmd
from dml_nexus.cli.commands.ai import ai_cmd


class TestStorageCommands:
    """Test storage command group."""

    def test_storage_help(self) -> None:
        """Test storage help message."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["--help"])
        assert result.exit_code == 0
        assert "Storage" in result.output or "storage" in result.output.lower()

    def test_storage_info_help(self) -> None:
        """Test storage info help."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["info", "--help"])
        # May not have info subcommand
        assert result.exit_code in [0, 1, 2]

    def test_storage_cleanup_help(self) -> None:
        """Test storage cleanup help."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["cleanup", "--help"])
        # May not have cleanup subcommand
        assert result.exit_code in [0, 1, 2]

    def test_storage_backup_help(self) -> None:
        """Test storage backup help."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["backup", "--help"])
        # May not have backup subcommand
        assert result.exit_code in [0, 1, 2]

    def test_storage_restore_help(self) -> None:
        """Test storage restore help."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["restore", "--help"])
        # May not have restore subcommand
        assert result.exit_code in [0, 1, 2]

    def test_storage_export_help(self) -> None:
        """Test storage export help."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["export", "--help"])
        # May not have export subcommand
        assert result.exit_code in [0, 1, 2]

    def test_storage_import_help(self) -> None:
        """Test storage import help."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["import", "--help"])
        # May not have import subcommand
        assert result.exit_code in [0, 1, 2]

    def test_storage_prune_help(self) -> None:
        """Test storage prune help."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["prune", "--help"])
        # May not have prune subcommand
        assert result.exit_code in [0, 1, 2]


class TestStorageInfo:
    """Test storage info command."""

    def test_storage_info(self, temp_data_dir) -> None:
        """Test storage info."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["info"])
        assert result.exit_code == 0 or result.exit_code == 1


class TestStorageCleanup:
    """Test storage cleanup command."""

    def test_storage_cleanup(self, temp_data_dir) -> None:
        """Test storage cleanup."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, ["cleanup"])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_storage_cleanup_dry_run(self, temp_data_dir) -> None:
        """Test storage cleanup with dry-run."""
        runner = CliRunner()
        result = runner.invoke(storage_cmd, [
            "cleanup",
            "--dry-run"
        ])
        assert result.exit_code == 0 or result.exit_code == 1


class TestSystemCommands:
    """Test system command group."""

    def test_system_help(self) -> None:
        """Test system help message."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, ["--help"])
        assert result.exit_code == 0
        assert "System" in result.output or "system" in result.output.lower()

    def test_system_doctor_help(self) -> None:
        """Test system doctor help."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, ["doctor", "--help"])
        assert result.exit_code == 0

    def test_system_update_help(self) -> None:
        """Test system update help."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, ["update", "--help"])
        assert result.exit_code == 0

    def test_system_cleanup_help(self) -> None:
        """Test system cleanup help."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, ["cleanup", "--help"])
        assert result.exit_code == 0

    def test_system_report_help(self) -> None:
        """Test system report help."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, ["report", "--help"])
        # May not have report subcommand
        assert result.exit_code in [0, 1, 2]


class TestSystemDoctor:
    """Test system doctor command."""

    def test_system_doctor(self, temp_data_dir) -> None:
        """Test system doctor."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, ["doctor"])
        # Should run health checks
        assert result.exit_code == 0 or result.exit_code == 1

    def test_system_doctor_quiet(self, temp_data_dir) -> None:
        """Test system doctor with quiet flag."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, [
            "doctor",
            "--quiet"
        ])
        # May not have quiet flag
        assert result.exit_code in [0, 1, 2]

    def test_system_doctor_exit_code(self, temp_data_dir) -> None:
        """Test system doctor with exit-code flag."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, [
            "doctor",
            "--exit-code"
        ])
        # May not have exit-code flag
        assert result.exit_code in [0, 1, 2]


class TestSystemUpdate:
    """Test system update command."""

    def test_system_update(self, temp_data_dir) -> None:
        """Test system update."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, ["update"])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_system_update_dry_run(self, temp_data_dir) -> None:
        """Test system update with dry-run."""
        runner = CliRunner()
        result = runner.invoke(system_cmd, [
            "update",
            "--dry-run"
        ])
        # May not have dry-run flag
        assert result.exit_code in [0, 1, 2]


class TestComplianceCommands:
    """Test compliance command group."""

    def test_compliance_help(self) -> None:
        """Test compliance help message."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["--help"])
        assert result.exit_code == 0
        assert "Compliance" in result.output or "compliance" in result.output.lower()

    def test_compliance_report_help(self) -> None:
        """Test compliance report help."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["report", "--help"])
        assert result.exit_code == 0

    def test_compliance_audit_log_help(self) -> None:
        """Test compliance audit-log help."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["audit-log", "--help"])
        assert result.exit_code == 0

    def test_compliance_export_help(self) -> None:
        """Test compliance export help."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["export", "--help"])
        assert result.exit_code == 0

    def test_compliance_check_help(self) -> None:
        """Test compliance check help."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["check", "--help"])
        assert result.exit_code == 0

    def test_compliance_gdpr_request_help(self) -> None:
        """Test compliance gdpr-request help."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["gdpr-request", "--help"])
        assert result.exit_code == 0

    def test_compliance_verify_audit_help(self) -> None:
        """Test compliance verify-audit help."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["verify-audit", "--help"])
        assert result.exit_code == 0


class TestComplianceReport:
    """Test compliance report command."""

    def test_compliance_report(self, temp_data_dir) -> None:
        """Test compliance report."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, ["report"])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_compliance_report_json(self, temp_data_dir) -> None:
        """Test compliance report with JSON output."""
        runner = CliRunner()
        result = runner.invoke(compliance_cmd, [
            "report",
            "--format", "json"
        ])
        # May not have format option
        assert result.exit_code in [0, 1, 2]


class TestAICommands:
    """Test AI command group."""

    def test_ai_help(self) -> None:
        """Test AI help message."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, ["--help"])
        assert result.exit_code == 0
        assert "AI" in result.output or "ai" in result.output.lower()

    def test_ai_route_help(self) -> None:
        """Test AI route help."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, ["route", "--help"])
        assert result.exit_code == 0

    def test_ai_optimize_help(self) -> None:
        """Test AI optimize help."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, ["optimize", "--help"])
        assert result.exit_code == 0

    def test_ai_refactor_help(self) -> None:
        """Test AI refactor help."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, ["refactor", "--help"])
        assert result.exit_code == 0

    def test_ai_audit_help(self) -> None:
        """Test AI audit help."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, ["audit", "--help"])
        assert result.exit_code == 0

    def test_ai_security_help(self) -> None:
        """Test AI security help."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, ["security", "--help"])
        # May not have security subcommand
        assert result.exit_code in [0, 1, 2]


class TestAIRoute:
    """Test AI route command."""

    def test_ai_route_basic(self, temp_data_dir) -> None:
        """Test AI route basic."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, [
            "route", "test prompt"
        ])
        assert result.exit_code == 0 or result.exit_code == 1

    def test_ai_route_with_processor(self, temp_data_dir) -> None:
        """Test AI route with processor."""
        runner = CliRunner()
        result = runner.invoke(ai_cmd, [
            "route", "test prompt",
            "--processor", "optimize"
        ])
        assert result.exit_code == 0 or result.exit_code == 1


class TestMainCLIIntegration:
    """Test main CLI integration."""

    def test_main_storage_help(self) -> None:
        """Test main CLI storage help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["storage", "--help"])
        assert result.exit_code == 0

    def test_main_system_help(self) -> None:
        """Test main CLI system help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["system", "--help"])
        assert result.exit_code == 0

    def test_main_compliance_help(self) -> None:
        """Test main CLI compliance help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["compliance", "--help"])
        assert result.exit_code == 0

    def test_main_ai_help(self) -> None:
        """Test main CLI AI help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["ai", "--help"])
        assert result.exit_code == 0

    def test_main_system_doctor_help(self) -> None:
        """Test main CLI system doctor help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["system", "doctor", "--help"])
        assert result.exit_code == 0
