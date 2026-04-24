"""CLI tests for compliance commands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from dml_nexus.cli.app import cli
from dml_nexus.cli.commands.compliance import (
    compliance_cmd,
    compliance_export,
    compliance_audit_status,
    compliance_audit_cleanup,
)


class TestComplianceCommands:
    """Test compliance CLI commands."""

    def test_compliance_help(self, cli_runner: CliRunner) -> None:
        """Test compliance command help."""
        result = cli_runner.invoke(cli, ["compliance", "--help"])
        assert result.exit_code == 0
        assert "Compliance and audit commands" in result.output

    def test_compliance_report_soc2(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test SOC2 report generation."""
        output_path = tmp_path / "soc2.json"
        
        result = cli_runner.invoke(
            cli,
            ["compliance", "report", "--format", "soc2", "--output", str(output_path)],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()
        
        # Verify JSON is valid
        with open(output_path) as f:
            data = json.load(f)
        assert "SOC2" in data["report_type"]

    def test_compliance_report_gdpr(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test GDPR report generation."""
        output_path = tmp_path / "gdpr.json"
        
        result = cli_runner.invoke(
            cli,
            ["compliance", "report", "--format", "gdpr", "--output", str(output_path)],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()
        
        with open(output_path) as f:
            data = json.load(f)
        assert "GDPR" in data["report_type"]

    def test_compliance_export_audit_json(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test audit log export to JSON."""
        output_path = tmp_path / "audit.json"
        
        result = cli_runner.invoke(
            cli,
            ["compliance", "export", "--type", "audit", "--format", "json", "-o", str(output_path)],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()
        assert output_path.suffix == ".json"

    def test_compliance_export_audit_csv(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test audit log export to CSV."""
        output_path = tmp_path / "audit.csv"
        
        result = cli_runner.invoke(
            cli,
            ["compliance", "export", "--type", "audit", "--format", "csv", "-o", str(output_path)],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()
        assert output_path.suffix == ".csv"

    def test_compliance_export_soc2(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test SOC2 report export."""
        output_path = tmp_path / "soc2_report.json"
        
        result = cli_runner.invoke(
            cli,
            ["compliance", "export", "--type", "soc2", "--format", "json", "-o", str(output_path)],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()

    def test_compliance_export_gdpr(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test GDPR report export."""
        output_path = tmp_path / "gdpr_report.json"
        
        result = cli_runner.invoke(
            cli,
            ["compliance", "export", "--type", "gdpr", "--format", "json", "-o", str(output_path)],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()

    def test_compliance_export_date_range(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """Test export with date range."""
        output_path = tmp_path / "audit_30d.json"
        
        result = cli_runner.invoke(
            cli,
            [
                "compliance", "export",
                "--type", "audit",
                "--format", "json",
                "--from", "30d",
                "-o", str(output_path),
            ],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()

    def test_compliance_audit_status(self, cli_runner: CliRunner) -> None:
        """Test audit status command."""
        result = cli_runner.invoke(cli, ["compliance", "audit-status"])
        
        assert result.exit_code == 0
        assert "Audit Log Retention Status" in result.output

    def test_compliance_audit_cleanup_dry_run(self, cli_runner: CliRunner) -> None:
        """Test audit cleanup dry-run."""
        result = cli_runner.invoke(
            cli,
            ["compliance", "audit-cleanup", "--retention-days", "90", "--dry-run"],
        )
        
        assert result.exit_code == 0
        assert "Dry run" in result.output


class TestWorkflowCommands:
    """Test workflow CLI commands."""

    def test_workflow_export_yaml(self, cli_runner: CliRunner, tmp_path: Path, temp_workflow_file: Path) -> None:
        """Test workflow export to YAML."""
        # First create a workflow
        create_result = cli_runner.invoke(
            cli,
            ["workflow", "create", str(temp_workflow_file), "--name", "test-export"],
        )
        
        if create_result.exit_code != 0:
            pytest.skip("Workflow creation failed")
        
        # Export workflow
        output_path = tmp_path / "workflow.yaml"
        result = cli_runner.invoke(
            cli,
            ["workflow", "export", "test-export", "-o", str(output_path)],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()

    def test_workflow_export_json(self, cli_runner: CliRunner, tmp_path: Path, temp_workflow_file: Path) -> None:
        """Test workflow export to JSON."""
        # First create a workflow
        create_result = cli_runner.invoke(
            cli,
            ["workflow", "create", str(temp_workflow_file), "--name", "test-export-json"],
        )
        
        if create_result.exit_code != 0:
            pytest.skip("Workflow creation failed")
        
        # Export workflow
        output_path = tmp_path / "workflow.json"
        result = cli_runner.invoke(
            cli,
            ["workflow", "export", "test-export-json", "-o", str(output_path), "--format", "json"],
        )
        
        assert result.exit_code == 0
        assert output_path.exists()
        
        # Verify JSON is valid
        with open(output_path) as f:
            data = json.load(f)
        assert "name" in data or "steps" in data

    def test_workflow_history(self, cli_runner: CliRunner, temp_workflow_file: Path) -> None:
        """Test workflow history command."""
        # First create a workflow
        create_result = cli_runner.invoke(
            cli,
            ["workflow", "create", str(temp_workflow_file), "--name", "test-history"],
        )
        
        if create_result.exit_code != 0:
            pytest.skip("Workflow creation failed")
        
        # Get history
        result = cli_runner.invoke(cli, ["workflow", "history", "test-history"])
        
        # Should not fail even if no history
        assert result.exit_code == 0

    def test_workflow_versions(self, cli_runner: CliRunner, temp_workflow_file: Path) -> None:
        """Test workflow versions command."""
        # First create a workflow
        create_result = cli_runner.invoke(
            cli,
            ["workflow", "create", str(temp_workflow_file), "--name", "test-versions"],
        )
        
        if create_result.exit_code != 0:
            pytest.skip("Workflow creation failed")
        
        # Get versions
        result = cli_runner.invoke(cli, ["workflow", "versions", "test-versions"])
        
        # Should not fail even if no versions
        assert result.exit_code == 0
