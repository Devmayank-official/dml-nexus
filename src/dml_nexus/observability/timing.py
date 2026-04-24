"""Timing and performance metrics."""

from __future__ import annotations

import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import wraps
from typing import Any, Generator

from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


@dataclass
class TimingResult:
    """Result of a timed operation."""

    operation: str
    duration_ms: float
    duration_seconds: float
    start_time: float
    end_time: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        """Return human-readable timing string."""
        return f"{self.operation}: {self.duration_ms:.2f}ms"


@contextmanager
def timed_operation(
    operation: str,
    log: bool = True,
    metadata: dict[str, Any] | None = None,
) -> Generator[TimingResult, None, None]:
    """Context manager for timing operations.

    Args:
        operation: Name of the operation being timed.
        log: If True, log the timing result.
        metadata: Optional metadata to include in the result.

    Yields:
        TimingResult with timing information.

    Example:
        ```python
        with timed_operation("database_query") as timing:
            result = db.query(sql)
        ```
    """
    start_time = time.perf_counter()
    result = TimingResult(
        operation=operation,
        duration_ms=0.0,
        duration_seconds=0.0,
        start_time=start_time,
        end_time=0.0,
        metadata=metadata or {},
    )

    try:
        yield result
    finally:
        end_time = time.perf_counter()
        result.end_time = end_time
        result.duration_seconds = end_time - start_time
        result.duration_ms = result.duration_seconds * 1000

        if log:
            logger.info(
                "operation_timed",
                operation=operation,
                duration_ms=result.duration_ms,
                **result.metadata,
            )


def timed(func: Any = None, *, log: bool = True) -> Any:
    """Decorator for timing function execution.

    Args:
        func: Function to decorate.
        log: If True, log the timing result.

    Returns:
        Decorated function with timing.

    Example:
        ```python
        @timed
        def slow_function():
            time.sleep(1)
        ```
    """

    def decorator(f: Any) -> Any:
        @wraps(f)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            with timed_operation(f.__name__, log=log):
                return f(*args, **kwargs)

        return wrapper

    if func is not None:
        return decorator(func)

    return decorator


class MetricsCollector:
    """Collect and aggregate performance metrics."""

    def __init__(self) -> None:
        """Initialize metrics collector."""
        self._metrics: dict[str, list[float]] = {}
        self._counts: dict[str, int] = {}
        self._totals: dict[str, float] = {}

    def record(self, operation: str, duration_ms: float) -> None:
        """Record a timing measurement.

        Args:
            operation: Name of the operation.
            duration_ms: Duration in milliseconds.
        """
        if operation not in self._metrics:
            self._metrics[operation] = []
            self._counts[operation] = 0
            self._totals[operation] = 0.0

        self._metrics[operation].append(duration_ms)
        self._counts[operation] += 1
        self._totals[operation] += duration_ms

    def get_stats(self, operation: str) -> dict[str, float] | None:
        """Get statistics for an operation.

        Args:
            operation: Name of the operation.

        Returns:
            Dictionary with min, max, avg, count, total or None if not found.
        """
        if operation not in self._metrics:
            return None

        values = self._metrics[operation]
        return {
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "count": self._counts[operation],
            "total": self._totals[operation],
        }

    def get_all_stats(self) -> dict[str, dict[str, float]]:
        """Get statistics for all operations.

        Returns:
            Dictionary mapping operation names to their statistics.
        """
        return {
            op: self.get_stats(op)  # type: ignore[misc]
            for op in self._metrics
            if self.get_stats(op) is not None
        }

    def reset(self) -> None:
        """Reset all collected metrics."""
        self._metrics.clear()
        self._counts.clear()
        self._totals.clear()


# Global metrics collector instance
_metrics_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector instance.

    Returns:
        Global MetricsCollector instance.
    """
    return _metrics_collector


__all__ = [
    "TimingResult",
    "timed_operation",
    "timed",
    "MetricsCollector",
    "get_metrics_collector",
]
