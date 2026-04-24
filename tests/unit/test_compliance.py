"""Unit tests for compliance reporting (SOC2, GDPR)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from dml_nexus.compliance.base import ComplianceReport, Control, ControlStatus
from dml_nexus.compliance.soc2 import SOC2ReportGenerator
from dml_nexus.compliance.gdpr import GDPRReportGenerator
from dml_nexus.compliance.exporter import ComplianceExporter


class TestControlStatus:
    """Test ControlStatus enum."""

    def test_control_status_values(self) -> None:
        """Test ControlStatus enum values."""
        assert ControlStatus.COMPLIANT.value == "COMPLIANT"
        assert ControlStatus.PARTIAL.value == "PARTIAL"
        assert ControlStatus.NON_COMPLIANT.value == "NON_COMPLIANT"
        assert ControlStatus.NOT_APPLICABLE.value == "NOT_APPLICABLE"


class TestControl:
    """Test Control dataclass."""

    def test_control_creation(self) -> None:
        """Test creating a Control."""
        control = Control(
            id="CC1.1",
            name="Test Control",
            description="Test description",
            status=ControlStatus.COMPLIANT,
            evidence=["Evidence 1"],
            findings=[],
            recommendations=["Recommendation 1"],
        )

        assert control.id == "CC1.1"
        assert control.name == "Test Control"
        assert control.status == ControlStatus.COMPLIANT
        assert len(control.evidence) == 1

    def test_control_to_dict(self) -> None:
        """Test Control to_dict method."""
        control = Control(
            id="CC1.1",
            name="Test",
            description="Desc",
            status=ControlStatus.COMPLIANT,
        )

        data = control.to_dict()
        assert data["id"] == "CC1.1"
        assert data["status"] == "COMPLIANT"


class TestComplianceReport:
    """Test ComplianceReport dataclass."""

    def test_report_creation(self) -> None:
        """Test creating a ComplianceReport."""
        report = ComplianceReport(
            report_type="SOC2",
            version="0.1.0",
        )

        assert report.report_type == "SOC2"
        assert report.version == "0.1.0"
        assert report.controls == {}

    def test_report_get_summary(self) -> None:
        """Test report summary calculation."""
        report = ComplianceReport(report_type="Test")
        report.controls["category1"] = [
            Control("C1", "Name", "Desc", ControlStatus.COMPLIANT),
            Control("C2", "Name", "Desc", ControlStatus.PARTIAL),
        ]

        summary = report.get_summary()
        assert summary["total"] == 2
        assert summary["compliant"] == 1
        assert summary["partial"] == 1


class TestSOC2ReportGenerator:
    """Test SOC2 report generation."""

    def test_soc2_generator_init(self) -> None:
        """Test SOC2ReportGenerator initialization."""
        generator = SOC2ReportGenerator()
        assert generator.app_version == "0.1.0"

    def test_soc2_report_generation(self) -> None:
        """Test SOC2 report generation."""
        generator = SOC2ReportGenerator()
        report = generator.generate()

        assert report.report_type == "SOC2"
        assert "CC1" in report.controls
        assert "CC2" in report.controls
        assert "CC3" in report.controls
        assert len(report.controls) >= 9  # CC1-CC9

    def test_soc2_report_summary(self) -> None:
        """Test SOC2 report summary."""
        generator = SOC2ReportGenerator()
        report = generator.generate()

        summary = report.summary
        assert "total" in summary
        assert summary["total"] > 0

    def test_soc2_report_metadata(self) -> None:
        """Test SOC2 report metadata."""
        generator = SOC2ReportGenerator()
        report = generator.generate()

        assert report.metadata["framework"] == "SOC2 Type II"
        assert "assessment_date" in report.metadata


class TestGDPRReportGenerator:
    """Test GDPR report generation."""

    def test_gdpr_generator_init(self) -> None:
        """Test GDPRReportGenerator initialization."""
        generator = GDPRReportGenerator()
        assert generator.app_version == "0.1.0"

    def test_gdpr_report_generation(self) -> None:
        """Test GDPR report generation."""
        generator = GDPRReportGenerator()
        report = generator.generate()

        assert report.report_type == "GDPR"
        assert "article_5" in report.controls
        assert "data_subject_rights" in report.controls
        assert "article_32" in report.controls

    def test_gdpr_article_5_controls(self) -> None:
        """Test GDPR Article 5 controls."""
        generator = GDPRReportGenerator()
        report = generator.generate()

        article_5 = report.controls["article_5"]
        assert len(article_5) >= 6  # 6 principles

    def test_gdpr_data_subject_rights(self) -> None:
        """Test GDPR data subject rights."""
        generator = GDPRReportGenerator()
        report = generator.generate()

        rights = report.controls["data_subject_rights"]
        assert len(rights) >= 6  # 6 rights


class TestComplianceExporter:
    """Test compliance data export."""

    def test_exporter_init(self) -> None:
        """Test ComplianceExporter initialization."""
        exporter = ComplianceExporter()
        assert exporter.audit_logger is not None

    def test_export_audit_logs_json(self, tmp_path: Any) -> None:
        """Test exporting audit logs to JSON."""
        exporter = ComplianceExporter()
        output_path = tmp_path / "audit.json"

        path = exporter.export_audit_logs(
            format="json",
            output_path=output_path,
            limit=10,
        )

        assert path.exists()
        assert path.suffix == ".json"

        # Verify JSON is valid
        with open(path) as f:
            data = json.load(f)
        assert isinstance(data, list)

    def test_export_compliance_report_soc2(self, tmp_path: Any) -> None:
        """Test exporting SOC2 report."""
        exporter = ComplianceExporter()
        output_path = tmp_path / "soc2.json"

        path = exporter.export_compliance_report(
            report_type="soc2",
            format="json",
            output_path=output_path,
        )

        assert path.exists()
        assert path.suffix == ".json"

    def test_export_compliance_report_gdpr(self, tmp_path: Any) -> None:
        """Test exporting GDPR report."""
        exporter = ComplianceExporter()
        output_path = tmp_path / "gdpr.json"

        path = exporter.export_compliance_report(
            report_type="gdpr",
            format="json",
            output_path=output_path,
        )

        assert path.exists()
        assert path.suffix == ".json"

    def test_export_invalid_format(self, tmp_path: Any) -> None:
        """Test export with invalid format."""
        exporter = ComplianceExporter()
        output_path = tmp_path / "audit.xml"

        with pytest.raises(ValueError, match="Unsupported format"):
            exporter.export_audit_logs(
                format="xml",  # type: ignore
                output_path=output_path,
            )

    def test_export_invalid_report_type(self, tmp_path: Any) -> None:
        """Test export with invalid report type."""
        exporter = ComplianceExporter()
        output_path = tmp_path / "report.json"

        with pytest.raises(ValueError, match="Unsupported report type"):
            exporter.export_compliance_report(
                report_type="invalid",  # type: ignore
                format="json",
                output_path=output_path,
            )
