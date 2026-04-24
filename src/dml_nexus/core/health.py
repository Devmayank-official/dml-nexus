"""Core health check module."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from enum import Enum

from dml_nexus.config import ConfigLoader


class HealthStatus(str, Enum):
    """Health check status."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class HealthCheck:
    """Result of a health check."""

    name: str
    status: HealthStatus
    message: str
    details: dict | None = None


class HealthChecker:
    """System health checker."""

    def __init__(self, config_loader: ConfigLoader) -> None:
        """Initialize health checker.

        Args:
            config_loader: Configuration loader instance.
        """
        self.config_loader = config_loader

    def check_all(self) -> list[HealthCheck]:
        """Run all health checks.

        Returns:
            List of health check results.
        """
        checks = [
            self._check_python_version(),
            self._check_config_directory(),
            self._check_data_directory(),
            self._check_write_permissions(),
            self._check_dependencies(),
        ]
        return checks

    def get_overall_status(self, checks: list[HealthCheck]) -> HealthStatus:
        """Determine overall health status.

        Args:
            checks: List of health check results.

        Returns:
            Overall health status.
        """
        if any(c.status == HealthStatus.UNHEALTHY for c in checks):
            return HealthStatus.UNHEALTHY
        if any(c.status == HealthStatus.DEGRADED for c in checks):
            return HealthStatus.DEGRADED
        return HealthStatus.HEALTHY

    def _check_python_version(self) -> HealthCheck:
        """Check Python version."""
        min_version = (3, 9)
        current_version = sys.version_info[:2]

        if current_version >= min_version:
            return HealthCheck(
                name="Python Version",
                status=HealthStatus.HEALTHY,
                message=f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            )
        else:
            return HealthCheck(
                name="Python Version",
                status=HealthStatus.UNHEALTHY,
                message=f"Python 3.9+ required, found {sys.version_info.major}.{sys.version_info.minor}",
            )

    def _check_config_directory(self) -> HealthCheck:
        """Check config directory accessibility."""
        config_dir = self.config_loader.config_dir

        if config_dir.parent.exists():
            return HealthCheck(
                name="Config Directory",
                status=HealthStatus.HEALTHY,
                message=str(config_dir),
            )
        else:
            return HealthCheck(
                name="Config Directory",
                status=HealthStatus.DEGRADED,
                message=f"Cannot access: {config_dir}",
            )

    def _check_data_directory(self) -> HealthCheck:
        """Check data directory accessibility."""
        data_dir = self.config_loader.data_dir

        if data_dir.parent.exists():
            return HealthCheck(
                name="Data Directory",
                status=HealthStatus.HEALTHY,
                message=str(data_dir),
            )
        else:
            return HealthCheck(
                name="Data Directory",
                status=HealthStatus.DEGRADED,
                message=f"Cannot access: {data_dir}",
            )

    def _check_write_permissions(self) -> HealthCheck:
        """Check write permissions to data directory."""
        data_dir = self.config_loader.data_dir

        try:
            test_file = data_dir / ".write_test"
            test_file.parent.mkdir(parents=True, exist_ok=True)
            test_file.touch()
            test_file.unlink()
            return HealthCheck(
                name="Write Permissions",
                status=HealthStatus.HEALTHY,
                message="Write access OK",
            )
        except Exception as e:
            return HealthCheck(
                name="Write Permissions",
                status=HealthStatus.UNHEALTHY,
                message=f"No write permission: {e}",
            )

    def _check_dependencies(self) -> HealthCheck:
        """Check required dependencies."""
        missing = []

        try:
            import click  # noqa: F401
        except ImportError:
            missing.append("click")

        try:
            import rich  # noqa: F401
        except ImportError:
            missing.append("rich")

        try:
            import yaml  # noqa: F401
        except ImportError:
            missing.append("pyyaml")

        try:
            import cryptography  # noqa: F401
        except ImportError:
            missing.append("cryptography")

        if missing:
            return HealthCheck(
                name="Dependencies",
                status=HealthStatus.UNHEALTHY,
                message=f"Missing: {', '.join(missing)}",
            )
        else:
            return HealthCheck(
                name="Dependencies",
                status=HealthStatus.HEALTHY,
                message="All dependencies installed",
            )
