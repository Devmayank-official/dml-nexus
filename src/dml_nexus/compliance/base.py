"""Base classes for compliance reporting."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ControlStatus(str, Enum):
    """Control compliance status."""

    COMPLIANT = "COMPLIANT"
    PARTIAL = "PARTIAL"
    NON_COMPLIANT = "NON_COMPLIANT"
    NOT_APPLICABLE = "NOT_APPLICABLE"


@dataclass
class Control:
    """Represents a compliance control.

    Attributes:
        id: Control identifier (e.g., "AC-1", "AU-2").
        name: Human-readable control name.
        description: Control description.
        status: Compliance status.
        evidence: List of evidence items.
        findings: List of findings or issues.
        recommendations: List of recommendations.
    """

    id: str
    name: str
    description: str
    status: ControlStatus = ControlStatus.NOT_APPLICABLE
    evidence: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert control to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "evidence": self.evidence,
            "findings": self.findings,
            "recommendations": self.recommendations,
        }


@dataclass
class ComplianceReport:
    """Base class for compliance reports.

    Attributes:
        report_type: Type of report (SOC2, GDPR, etc.).
        generated_at: Report generation timestamp.
        version: DML Nexus version.
        controls: Dictionary of control categories to controls.
        summary: Report summary statistics.
        metadata: Additional metadata.
    """

    report_type: str
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    version: str = "0.1.0"
    controls: dict[str, list[Control]] = field(default_factory=dict)
    summary: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "report_type": self.report_type,
            "generated_at": self.generated_at.isoformat(),
            "version": self.version,
            "controls": {
                category: [control.to_dict() for control in controls]
                for category, controls in self.controls.items()
            },
            "summary": self.summary,
            "metadata": self.metadata,
        }

    def get_summary(self) -> dict[str, int]:
        """Get compliance summary statistics.

        Returns:
            Dictionary with counts by status.
        """
        counts = {
            "total": 0,
            "compliant": 0,
            "partial": 0,
            "non_compliant": 0,
            "not_applicable": 0,
        }

        for controls in self.controls.values():
            for control in controls:
                counts["total"] += 1
                if control.status == ControlStatus.COMPLIANT:
                    counts["compliant"] += 1
                elif control.status == ControlStatus.PARTIAL:
                    counts["partial"] += 1
                elif control.status == ControlStatus.NON_COMPLIANT:
                    counts["non_compliant"] += 1
                elif control.status == ControlStatus.NOT_APPLICABLE:
                    counts["not_applicable"] += 1

        self.summary = counts
        return counts


__all__ = ["ControlStatus", "Control", "ComplianceReport"]
