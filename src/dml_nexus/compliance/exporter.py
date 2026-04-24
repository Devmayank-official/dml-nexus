"""Compliance data exporter for audit logs and reports.

Provides export functionality for:
- Audit logs (JSON, CSV)
- SOC2 reports (JSON)
- GDPR reports (JSON)
- Custom date range filtering

Usage:
    from dml_nexus.compliance.exporter import ComplianceExporter

    exporter = ComplianceExporter()

    # Export audit logs
    exporter.export_audit_logs(
        start_date=datetime(2026, 1, 1),
        end_date=datetime(2026, 3, 7),
        format="csv",
        output_path="audit_q1.csv",
    )

    # Export compliance report
    exporter.export_compliance_report(
        report_type="soc2",
        format="json",
        output_path="soc2_report.json",
    )
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from dml_nexus.compliance.gdpr import GDPRReportGenerator
from dml_nexus.compliance.soc2 import SOC2ReportGenerator
from dml_nexus.observability.audit import AuditLogger, get_audit_logger
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)

ExportFormat = Literal["json", "csv"]
ReportType = Literal["soc2", "gdpr", "audit"]


class ComplianceExporter:
    """Exports compliance data in various formats.

    Supports:
        - JSON export (machine-readable)
        - CSV export (spreadsheet-compatible)
        - Date range filtering
        - Large file handling

    Example:
        exporter = ComplianceExporter()
        path = exporter.export_audit_logs(
            format="csv",
            output_path="audit.csv",
        )
    """

    def __init__(self, audit_logger: AuditLogger | None = None) -> None:
        """Initialize compliance exporter.

        Args:
            audit_logger: Audit logger instance.
        """
        self.audit_logger = audit_logger or get_audit_logger()

    def export_audit_logs(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 10000,
        format: ExportFormat = "json",
        output_path: Path | str | None = None,
    ) -> Path:
        """Export audit logs to file.

        Args:
            start_date: Filter logs from this date (inclusive).
            end_date: Filter logs until this date (inclusive).
            limit: Maximum number of logs to export.
            format: Export format ("json" or "csv").
            output_path: Output file path. If None, generates timestamped filename.

        Returns:
            Path to exported file.

        Raises:
            ValueError: If format is unsupported.
        """
        # Query audit logs
        logs = self.audit_logger.query(
            start_time=start_date.isoformat() if start_date else None,
            end_time=end_date.isoformat() if end_date else None,
            limit=limit,
        )

        # Generate output path if not provided
        if output_path is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            output_path = Path(f"audit_export_{timestamp}.{format}")
        else:
            output_path = Path(output_path)

        # Export to requested format
        if format.lower() == "json":
            self._export_json(logs, output_path)
        elif format.lower() == "csv":
            self._export_csv(logs, output_path, self._get_audit_log_fieldnames())
        else:
            raise ValueError(f"Unsupported format: {format}. Use 'json' or 'csv'.")

        logger.info(
            "audit_logs_exported",
            path=str(output_path),
            count=len(logs),
            format=format,
        )
        return output_path

    def export_compliance_report(
        self,
        report_type: ReportType,
        format: ExportFormat = "json",
        output_path: Path | str | None = None,
    ) -> Path:
        """Export compliance report to file.

        Args:
            report_type: Type of report ("soc2", "gdpr", or "audit").
            format: Export format ("json" or "csv").
            output_path: Output file path.

        Returns:
            Path to exported file.

        Raises:
            ValueError: If report_type or format is unsupported.
        """
        # Generate report
        if report_type.lower() == "soc2":
            report = SOC2ReportGenerator().generate()
            report_dict = report.to_dict()
        elif report_type.lower() == "gdpr":
            report = GDPRReportGenerator().generate()
            report_dict = report.to_dict()
        elif report_type.lower() == "audit":
            # Export audit summary
            report_dict = {
                "report_type": "audit_summary",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "logs": self.audit_logger.get_logs(limit=1000),
            }
        else:
            raise ValueError(f"Unsupported report type: {report_type}")

        # Generate output path if not provided
        if output_path is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            output_path = Path(f"{report_type}_report_{timestamp}.{format}")
        else:
            output_path = Path(output_path)

        # Export to requested format
        if format.lower() == "json":
            self._export_json([report_dict] if report_type != "audit" else report_dict, output_path)
        elif format.lower() == "csv":
            if report_type == "audit":
                # Flatten audit logs for CSV
                self._export_csv(
                    report_dict.get("logs", []),
                    output_path,
                    self._get_audit_log_fieldnames(),
                )
            else:
                # Convert report to flat structure for CSV
                flat = self._flatten_report(report_dict)
                self._export_csv(flat, output_path, ["category", "key", "value"])
        else:
            raise ValueError(f"Unsupported format: {format}")

        logger.info(
            "compliance_report_exported",
            path=str(output_path),
            report_type=report_type,
            format=format,
        )
        return output_path

    def _export_json(self, data: Any, output_path: Path) -> None:
        """Export data to JSON file.

        Args:
            data: Data to export.
            output_path: Output file path.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)

    def _export_csv(
        self,
        data: list[dict[str, Any]],
        output_path: Path,
        fieldnames: list[str],
    ) -> None:
        """Export data to CSV file.

        Args:
            data: List of dictionaries to export.
            output_path: Output file path.
            fieldnames: CSV column names.
        """
        if not data:
            logger.warning("no_data_to_export")
            # Create empty file with headers
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(fieldnames)
            return

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(data)

    def _get_audit_log_fieldnames(self) -> list[str]:
        """Get field names for audit log CSV export.

        Returns:
            List of field names.
        """
        return [
            "id",
            "timestamp",
            "action",
            "actor",
            "resource",
            "resource_type",
            "details",
            "ip_address",
            "user_agent",
            "outcome",
            "error_code",
        ]

    def _flatten_report(
        self,
        data: dict[str, Any],
        prefix: str = "",
    ) -> list[dict[str, str]]:
        """Flatten nested report dictionary for CSV export.

        Args:
            data: Nested dictionary to flatten.
            prefix: Key prefix for nested items.

        Returns:
            List of flat dictionaries.
        """
        flat = []

        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                flat.extend(self._flatten_report(value, full_key))
            elif isinstance(value, list):
                flat.append({
                    "category": full_key,
                    "key": "count",
                    "value": str(len(value)),
                })
            else:
                flat.append({
                    "category": prefix or "root",
                    "key": key,
                    "value": str(value),
                })

        return flat


__all__ = ["ComplianceExporter"]
