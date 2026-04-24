"""Observability package - logging, metrics, timing, and audit."""

from __future__ import annotations

from dml_nexus.observability.audit import AuditEntry, AuditLogger, get_audit_logger
from dml_nexus.observability.logging import get_logger, setup_logging
from dml_nexus.observability.metrics import (
    MetricPoint,
    MetricsStore,
    get_metrics_store,
    record_metric,
)
from dml_nexus.observability.timing import (
    MetricsCollector,
    TimingResult,
    get_metrics_collector,
    timed,
    timed_operation,
)

__all__ = [
    # Logging
    "get_logger",
    "setup_logging",
    # Metrics
    "MetricPoint",
    "MetricsStore",
    "get_metrics_store",
    "record_metric",
    # Timing
    "TimingResult",
    "timed_operation",
    "timed",
    "MetricsCollector",
    "get_metrics_collector",
    # Audit
    "AuditEntry",
    "AuditLogger",
    "get_audit_logger",
]
