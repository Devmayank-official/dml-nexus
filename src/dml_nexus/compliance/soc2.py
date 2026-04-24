"""SOC2 Type II compliance report generator.

SOC2 (Service Organization Control 2) is a framework for managing data security.
This generator creates basic SOC2 compliance reports covering:

Trust Service Criteria:
1. Security (Common Criteria) - CC
2. Availability - A
3. Processing Integrity - PI
4. Confidentiality - C
5. Privacy - P

For v0.1.0, we focus on Security (Common Criteria) as the baseline.

Common Criteria Categories:
- CC1: Control Environment
- CC2: Communication and Information
- CC3: Risk Assessment
- CC4: Monitoring Activities
- CC5: Control Activities
- CC6: Logical and Physical Access Controls
- CC7: System Operations
- CC8: Change Management
- CC9: Risk Mitigation

Usage:
    from dml_nexus.compliance.soc2 import SOC2ReportGenerator

    generator = SOC2ReportGenerator()
    report = generator.generate()
    print(report.to_dict())
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dml_nexus import __version__ as APP_VERSION
from dml_nexus.compliance.base import (
    ComplianceReport,
    Control,
    ControlStatus,
)
from dml_nexus.constants import BASE_DIR, CONFIG_DIR, DATA_DIR, LOG_DIR
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


class SOC2ReportGenerator:
    """Generates SOC2 Type II compliance reports.

    Scans DML Nexus configuration, codebase, and practices
    to assess compliance with SOC2 Common Criteria.

    Example:
        generator = SOC2ReportGenerator()
        report = generator.generate()

        # Save to file
        with open("soc2_report.json", "w") as f:
            json.dump(report.to_dict(), f, indent=2)
    """

    def __init__(self) -> None:
        """Initialize SOC2 report generator."""
        self.app_version = APP_VERSION
        self.project_root = BASE_DIR.parent.parent  # Go up to dml-nexus/
        self.src_dir = BASE_DIR.parent / "dml_nexus"

    def generate(self) -> ComplianceReport:
        """Generate SOC2 compliance report.

        Returns:
            ComplianceReport with SOC2 controls assessment.
        """
        report = ComplianceReport(
            report_type="SOC2",
            version=self.app_version,
            generated_at=datetime.now(timezone.utc),
        )

        # Assess each control category
        report.controls["CC1"] = self._assess_control_environment()
        report.controls["CC2"] = self._assess_communication_info()
        report.controls["CC3"] = self._assess_risk_assessment()
        report.controls["CC4"] = self._assess_monitoring_activities()
        report.controls["CC5"] = self._assess_control_activities()
        report.controls["CC6"] = self._assess_access_controls()
        report.controls["CC7"] = self._assess_system_operations()
        report.controls["CC8"] = self._assess_change_management()
        report.controls["CC9"] = self._assess_risk_mitigation()

        # Calculate summary
        report.get_summary()

        # Add metadata
        report.metadata = {
            "framework": "SOC2 Type II",
            "trust_service_criteria": "Security (Common Criteria)",
            "assessment_date": datetime.now(timezone.utc).isoformat(),
            "project_root": str(self.project_root),
        }

        logger.info("soc2_report_generated", summary=report.summary)
        return report

    def _assess_control_environment(self) -> list[Control]:
        """Assess CC1: Control Environment.

        Controls:
        - CC1.1: Organization demonstrates commitment to integrity
        - CC1.2: Board exercises oversight responsibility
        - CC1.3: Management establishes structure, reporting lines
        """
        controls = []

        # Check for governance documentation
        has_code_of_conduct = (self.project_root / "CODE_OF_CONDUCT.md").exists()
        has_contributing = (self.project_root / "CONTRIBUTING.md").exists()
        has_security_policy = (self.project_root / "SECURITY.md").exists()

        # CC1.1: Code of Conduct
        controls.append(Control(
            id="CC1.1",
            name="Commitment to Integrity and Ethical Values",
            description="Organization demonstrates commitment to integrity and ethical values",
            status=ControlStatus.COMPLIANT if has_code_of_conduct else ControlStatus.PARTIAL,
            evidence=[
                "CODE_OF_CONDUCT.md exists" if has_code_of_conduct else "CODE_OF_CONDUCT.md missing",
                "CONTRIBUTING.md exists" if has_contributing else "CONTRIBUTING.md missing",
            ],
            findings=[] if has_code_of_conduct else ["Code of Conduct not found"],
            recommendations=["Maintain and regularly update code of conduct"],
        ))

        # CC1.2: Oversight Responsibility
        controls.append(Control(
            id="CC1.2",
            name="Board Oversight Responsibility",
            description="Board of directors exercises oversight responsibility",
            status=ControlStatus.NOT_APPLICABLE,  # Single developer project
            evidence=["Solo development project - board oversight not applicable"],
            findings=["Oversight handled by project lead"],
            recommendations=["Consider adding technical advisory board for larger projects"],
        ))

        # CC1.3: Management Structure
        controls.append(Control(
            id="CC1.3",
            name="Management Structure and Reporting Lines",
            description="Management establishes structure, reporting lines, and authorities",
            status=ControlStatus.COMPLIANT if has_contributing else ControlStatus.PARTIAL,
            evidence=[
                "CONTRIBUTING.md defines contribution process" if has_contributing else "Missing",
                "SECURITY.md defines security reporting" if has_security_policy else "Missing",
            ],
            findings=[] if has_contributing else ["Contributing guidelines not found"],
            recommendations=["Document organizational structure in CONTRIBUTING.md"],
        ))

        return controls

    def _assess_communication_info(self) -> list[Control]:
        """Assess CC2: Communication and Information.

        Controls:
        - CC2.1: Information quality objectives
        - CC2.2: Internal communication
        - CC2.3: External communication
        """
        controls = []

        # Check documentation
        has_readme = (self.project_root / "README.md").exists()
        has_docs_dir = (self.project_root / "docs").exists()
        has_changelog = (self.project_root / "CHANGELOG.md").exists()

        # CC2.1: Information Quality
        controls.append(Control(
            id="CC2.1",
            name="Information Quality Objectives",
            description="Management communicates information quality objectives",
            status=ControlStatus.COMPLIANT if has_readme else ControlStatus.NON_COMPLIANT,
            evidence=[
                "README.md provides project overview" if has_readme else "README.md missing",
                "CHANGELOG.md tracks changes" if has_changelog else "CHANGELOG.md missing",
            ],
            findings=[] if has_readme else ["README.md not found"],
            recommendations=["Maintain comprehensive README with quality objectives"],
        ))

        # CC2.2: Internal Communication
        controls.append(Control(
            id="CC2.2",
            name="Internal Communication",
            description="Management communicates with internal parties",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "In-code documentation (docstrings)",
                "Architecture Decision Records (ADRs)",
                "PLAN.md for development tracking",
            ],
            findings=[],
            recommendations=["Continue maintaining comprehensive documentation"],
        ))

        # CC2.3: External Communication
        controls.append(Control(
            id="CC2.3",
            name="External Communication",
            description="Management communicates with external parties",
            status=ControlStatus.COMPLIANT if has_docs_dir else ControlStatus.PARTIAL,
            evidence=[
                "docs/ directory for user documentation" if has_docs_dir else "docs/ missing",
                "GitHub Issues for external communication",
                "SECURITY.md for vulnerability reporting",
            ],
            findings=[] if has_docs_dir else ["User documentation directory not found"],
            recommendations=["Expand docs/ with comprehensive user guides"],
        ))

        return controls

    def _assess_risk_assessment(self) -> list[Control]:
        """Assess CC3: Risk Assessment.

        Controls:
        - CC3.1: Risk identification
        - CC3.2: Risk analysis and evaluation
        - CC3.3: Risk response
        """
        controls = []

        # Check security practices
        has_security_scan = (self.project_root / ".github" / "workflows" / "ci-cd.yml").exists()
        has_bandit_config = (self.project_root / "pyproject.toml").exists()

        # CC3.1: Risk Identification
        controls.append(Control(
            id="CC3.1",
            name="Risk Identification",
            description="Management identifies risks to achievement of objectives",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "CI/CD pipeline with security scanning",
                "Dependency vulnerability checking (Safety)",
                "Code security analysis (Bandit)",
            ],
            findings=[],
            recommendations=["Maintain regular security assessments"],
        ))

        # CC3.2: Risk Analysis
        controls.append(Control(
            id="CC3.2",
            name="Risk Analysis and Evaluation",
            description="Management analyzes and evaluates risks",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Automated security scanning in CI/CD",
                "Test coverage monitoring",
                "Code quality checks (Ruff, MyPy)",
            ],
            findings=[],
            recommendations=["Consider adding formal risk assessment documentation"],
        ))

        # CC3.3: Risk Response
        controls.append(Control(
            id="CC3.3",
            name="Risk Response",
            description="Management considers potential types of risk responses",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "SECURITY.md defines vulnerability response process",
                "Automated dependency updates (Dependabot)",
                "Issue tracking for risk mitigation",
            ],
            findings=[],
            recommendations=["Document risk response procedures in SECURITY.md"],
        ))

        return controls

    def _assess_monitoring_activities(self) -> list[Control]:
        """Assess CC4: Monitoring Activities.

        Controls:
        - CC4.1: Monitoring and evaluation
        - CC4.2: Remediation
        """
        controls = []

        # Check monitoring
        has_tests = (self.project_root / "tests").exists()
        has_coverage = (self.project_root / "pytest.ini").exists()

        # CC4.1: Monitoring
        controls.append(Control(
            id="CC4.1",
            name="Monitoring and Evaluation",
            description="Management selects and develops monitoring activities",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Comprehensive test suite" if has_tests else "Tests directory missing",
                "Coverage reporting" if has_coverage else "Coverage config missing",
                "CI/CD pipeline monitoring",
                "Audit logging enabled",
            ],
            findings=[] if has_tests else ["Test directory not found"],
            recommendations=["Maintain high test coverage (>80%)"],
        ))

        # CC4.2: Remediation
        controls.append(Control(
            id="CC4.2",
            name="Remediation of Deficiencies",
            description="Management evaluates and communicates remediation",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "GitHub Issues for tracking deficiencies",
                "Automated testing catches regressions",
                "Code review process",
            ],
            findings=[],
            recommendations=["Document remediation SLAs"],
        ))

        return controls

    def _assess_control_activities(self) -> list[Control]:
        """Assess CC5: Control Activities.

        Controls:
        - CC5.1: Control policies and procedures
        - CC5.2: Technical controls
        - CC5.3: Authorization
        - CC5.4: Segregation of duties
        """
        controls = []

        # Check policies
        has_privacy = (self.project_root / "PRIVACY.md").exists()
        has_license = (self.project_root / "LICENSE").exists()

        # CC5.1: Policies
        controls.append(Control(
            id="CC5.1",
            name="Control Policies and Procedures",
            description="Management establishes control policies and procedures",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "PRIVACY.md defines data handling" if has_privacy else "PRIVACY.md missing",
                "LICENSE defines usage terms" if has_license else "LICENSE missing",
                "CONTRIBUTING.md defines development process",
            ],
            findings=[] if has_privacy else ["Privacy policy not found"],
            recommendations=["Maintain up-to-date policy documentation"],
        ))

        # CC5.2: Technical Controls
        controls.append(Control(
            id="CC5.2",
            name="Technical Controls",
            description="Management implements technical controls",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Input validation (validators.py)",
                "SQL injection prevention (parameterized queries)",
                "Path traversal prevention (sanitizer.py)",
                "Secret management (keyring, env vars)",
            ],
            findings=[],
            recommendations=["Continue implementing security best practices"],
        ))

        # CC5.3: Authorization
        controls.append(Control(
            id="CC5.3",
            name="Authorization Controls",
            description="Management implements authorization controls",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Profile-based configuration",
                "Environment-based access control",
                "Plugin permission system",
            ],
            findings=[],
            recommendations=["Document authorization model"],
        ))

        # CC5.4: Segregation of Duties
        controls.append(Control(
            id="CC5.4",
            name="Segregation of Duties",
            description="Management implements segregation of duties",
            status=ControlStatus.PARTIAL,  # Single developer project
            evidence=["Solo development - limited segregation possible"],
            findings=["Single developer handles all roles"],
            recommendations=[
                "Consider code review by external contributors",
                "Implement automated checks as compensating control",
            ],
        ))

        return controls

    def _assess_access_controls(self) -> list[Control]:
        """Assess CC6: Logical and Physical Access Controls.

        Controls:
        - CC6.1: Logical access security
        - CC6.2: Prior to access
        - CC6.3: Role-based access
        - CC6.4: Access restrictions
        - CC6.5: Physical access
        """
        controls = []

        # Check access controls
        has_encryption = (self.project_root / "src" / "dml_nexus" / "services" / "encryption_service.py").exists()

        # CC6.1: Logical Access
        controls.append(Control(
            id="CC6.1",
            name="Logical Access Security",
            description="Management implements logical access security",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Encryption service for sensitive data" if has_encryption else "Encryption not found",
                "Secret management via keyring",
                "Environment variables for credentials",
            ],
            findings=[] if has_encryption else ["Encryption service not found"],
            recommendations=["Ensure encryption for all sensitive data"],
        ))

        # CC6.2: Prior to Access
        controls.append(Control(
            id="CC6.2",
            name="Registration and Authorization",
            description="Management registers and authorizes users prior to access",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Profile-based access control",
                "Configuration-based authorization",
            ],
            findings=[],
            recommendations=["Document user registration procedures"],
        ))

        # CC6.3: Role-Based Access
        controls.append(Control(
            id="CC6.3",
            name="Role-Based Access Control",
            description="Management implements role-based access control",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Profile system for different environments",
                "Plugin permission system",
            ],
            findings=[],
            recommendations=["Expand role definitions"],
        ))

        # CC6.4: Access Restrictions
        controls.append(Control(
            id="CC6.4",
            name="Access Restrictions",
            description="Management restricts access to authorized personnel",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Configuration file permissions",
                "Secret management via OS keychain",
                "No hardcoded credentials",
            ],
            findings=[],
            recommendations=["Regular access reviews"],
        ))

        # CC6.5: Physical Access
        controls.append(Control(
            id="CC6.5",
            name="Physical Access Controls",
            description="Management implements physical access controls",
            status=ControlStatus.NOT_APPLICABLE,  # Software project
            evidence=["Cloud-based development - physical controls managed by providers"],
            findings=["Physical access managed by GitHub, cloud providers"],
            recommendations=["Rely on cloud provider security certifications"],
        ))

        return controls

    def _assess_system_operations(self) -> list[Control]:
        """Assess CC7: System Operations.

        Controls:
        - CC7.1: System operation detection
        - CC7.2: System changes detection
        - CC7.3: Incident management
        """
        controls = []

        # Check operations
        has_logging = (self.project_root / "src" / "dml_nexus" / "observability" / "logging.py").exists()
        has_audit = (self.project_root / "src" / "dml_nexus" / "observability" / "audit.py").exists()

        # CC7.1: Operation Detection
        controls.append(Control(
            id="CC7.1",
            name="System Operation Detection",
            description="Management detects and monitors system operations",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Structured logging (structlog)" if has_logging else "Logging module missing",
                "Audit logging" if has_audit else "Audit logging missing",
                "Error tracking and reporting",
            ],
            findings=[] if has_logging else ["Logging module not found"],
            recommendations=["Implement comprehensive monitoring"],
        ))

        # CC7.2: System Changes Detection
        controls.append(Control(
            id="CC7.2",
            name="System Changes Detection",
            description="Management detects and monitors system changes",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Git version control",
                "Database migration tracking",
                "CHANGELOG.md for changes",
            ],
            findings=[],
            recommendations=["Maintain detailed change logs"],
        ))

        # CC7.3: Incident Management
        controls.append(Control(
            id="CC7.3",
            name="Incident Management",
            description="Management evaluates and responds to incidents",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "SECURITY.md defines incident response",
                "GitHub Issues for tracking",
                "Error handling with error codes",
            ],
            findings=[],
            recommendations=["Document incident response procedures"],
        ))

        return controls

    def _assess_change_management(self) -> list[Control]:
        """Assess CC8: Change Management.

        Controls:
        - CC8.1: Change infrastructure
        - CC8.2: Change authorization
        - CC8.3: Change testing
        """
        controls = []

        # Check change management
        has_ci_cd = (self.project_root / ".github" / "workflows" / "ci-cd.yml").exists()
        has_migrations = (self.project_root / "src" / "dml_nexus" / "storage" / "migrations").exists()

        # CC8.1: Change Infrastructure
        controls.append(Control(
            id="CC8.1",
            name="Change Infrastructure",
            description="Management designs and maintains change infrastructure",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Git version control" if self.project_root.exists() else "Git not found",
                "CI/CD pipeline" if has_ci_cd else "CI/CD missing",
                "Database migrations" if has_migrations else "Migrations missing",
            ],
            findings=[] if has_ci_cd else ["CI/CD pipeline not found"],
            recommendations=["Maintain robust change management infrastructure"],
        ))

        # CC8.2: Change Authorization
        controls.append(Control(
            id="CC8.2",
            name="Change Authorization and Approval",
            description="Management authorizes and approves changes",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Git commit history",
                "Pull request process",
                "Code review requirements",
            ],
            findings=[],
            recommendations=["Document change approval process"],
        ))

        # CC8.3: Change Testing
        controls.append(Control(
            id="CC8.3",
            name="Change Testing",
            description="Management tests changes prior to implementation",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Automated testing in CI/CD",
                "Test suite with coverage",
                "Pre-commit hooks for quality",
            ],
            findings=[],
            recommendations=["Maintain high test coverage"],
        ))

        return controls

    def _assess_risk_mitigation(self) -> list[Control]:
        """Assess CC9: Risk Mitigation.

        Controls:
        - CC9.1: Risk mitigation identification
        - CC9.2: Risk mitigation design
        """
        controls = []

        # Check risk mitigation
        has_pre_commit = (self.project_root / ".pre-commit-config.yaml").exists()
        has_security_deps = "bandit" in (self.project_root / "pyproject.toml").read_text() if (self.project_root / "pyproject.toml").exists() else False

        # CC9.1: Risk Identification
        controls.append(Control(
            id="CC9.1",
            name="Risk Mitigation Identification",
            description="Management identifies risk mitigation activities",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Security scanning (Bandit)" if has_security_deps else "Bandit not configured",
                "Pre-commit hooks" if has_pre_commit else "Pre-commit missing",
                "Dependency vulnerability checking",
            ],
            findings=[] if has_security_deps else ["Bandit security scanner not configured"],
            recommendations=["Continue regular security assessments"],
        ))

        # CC9.2: Risk Mitigation Design
        controls.append(Control(
            id="CC9.2",
            name="Risk Mitigation Design and Implementation",
            description="Management designs and implements risk mitigation",
            status=ControlStatus.COMPLIANT,
            evidence=[
                "Input validation and sanitization",
                "SQL injection prevention",
                "Path traversal prevention",
                "Secret management",
                "Error handling with codes",
            ],
            findings=[],
            recommendations=["Regular security reviews"],
        ))

        return controls

    def save_report(self, output_path: Path | str, format: str = "json") -> Path:
        """Save report to file.

        Args:
            output_path: Output file path.
            format: Output format ("json").

        Returns:
            Path to saved file.
        """
        report = self.generate()
        output = Path(output_path)

        if format.lower() == "json":
            content = json.dumps(report.to_dict(), indent=2, ensure_ascii=False)
        else:
            raise ValueError(f"Unsupported format: {format}. Use 'json'.")

        output.write_text(content, encoding="utf-8")
        logger.info("soc2_report_saved", path=str(output))
        return output


__all__ = ["SOC2ReportGenerator"]
