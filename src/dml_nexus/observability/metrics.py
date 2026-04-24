"""Metrics collection and time-series storage."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dml_nexus.constants import DATA_DIR
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


@dataclass
class MetricPoint:
    """Represents a single metric data point."""

    name: str
    value: float
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    tags: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "value": self.value,
            "timestamp": self.timestamp,
            "tags": json.dumps(self.tags),
            "metadata": json.dumps(self.metadata),
        }


class MetricsStore:
    """Time-series metrics storage using SQLite.

    Features:
        - Automatic retention policy (90 days default)
        - Tag-based querying
        - Aggregation functions (avg, min, max, sum, count)
        - Sparkline data for terminal visualization
    """

    def __init__(self, db_path: Path | None = None, retention_days: int = 90) -> None:
        """Initialize metrics store.

        Args:
            db_path: Path to metrics database. Defaults to DATA_DIR/metrics.db.
            retention_days: Number of days to retain metrics.
        """
        if db_path is None:
            db_path = DATA_DIR / "metrics.db"

        self.db_path = db_path
        self.retention_days = retention_days
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the metrics database."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(str(self.db_path))
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    name TEXT NOT NULL,
                    value REAL NOT NULL,
                    tags TEXT DEFAULT '{}',
                    metadata TEXT DEFAULT '{}'
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(name)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics(timestamp)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_metrics_name_ts ON metrics(name, timestamp)"
            )
            conn.commit()
        finally:
            conn.close()

    def record(
        self,
        name: str,
        value: float,
        tags: dict[str, str] | None = None,
        metadata: dict[str, Any] | None = None,
        timestamp: str | None = None,
    ) -> None:
        """Record a metric data point.

        Args:
            name: Metric name.
            value: Metric value.
            tags: Optional tags for filtering.
            metadata: Optional metadata.
            timestamp: Optional timestamp (defaults to now).
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc).isoformat()

        tags = tags or {}
        metadata = metadata or {}

        conn = sqlite3.connect(str(self.db_path))
        try:
            conn.execute(
                """
                INSERT INTO metrics (timestamp, name, value, tags, metadata)
                VALUES (?, ?, ?, ?, ?)
            """,
                (timestamp, name, value, json.dumps(tags), json.dumps(metadata)),
            )
            conn.commit()
        finally:
            conn.close()

        logger.debug("metric_recorded", name=name, value=value)

    def query(
        self,
        name: str,
        start_time: str | None = None,
        end_time: str | None = None,
        tags: dict[str, str] | None = None,
        limit: int = 1000,
    ) -> list[MetricPoint]:
        """Query metrics by name and time range.

        Args:
            name: Metric name.
            start_time: Start timestamp (ISO format).
            end_time: End timestamp (ISO format).
            tags: Filter by tags.
            limit: Maximum number of results.

        Returns:
            List of MetricPoint objects.
        """
        conn = sqlite3.connect(str(self.db_path))
        try:
            query = "SELECT timestamp, name, value, tags, metadata FROM metrics WHERE name = ?"
            params: list[Any] = [name]

            if start_time:
                query += " AND timestamp >= ?"
                params.append(start_time)
            if end_time:
                query += " AND timestamp <= ?"
                params.append(end_time)

            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)

            cursor = conn.execute(query, params)
            return [
                MetricPoint(
                    name=row[1],
                    value=row[2],
                    timestamp=row[0],
                    tags=json.loads(row[3] or "{}"),
                    metadata=json.loads(row[4] or "{}"),
                )
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

    def aggregate(
        self,
        name: str,
        function: str,
        start_time: str | None = None,
        end_time: str | None = None,
        tags: dict[str, str] | None = None,
        group_by: str | None = None,
    ) -> dict[str, float] | float:
        """Calculate aggregation over metrics.

        Args:
            name: Metric name.
            function: Aggregation function (avg, min, max, sum, count).
            start_time: Start timestamp.
            end_time: End timestamp.
            tags: Filter by tags.
            group_by: Group by time interval or tag.

        Returns:
            Aggregation result or dict of results if grouped.
        """
        conn = sqlite3.connect(str(self.db_path))
        try:
            func_map = {
                "avg": "AVG(value)",
                "min": "MIN(value)",
                "max": "MAX(value)",
                "sum": "SUM(value)",
                "count": "COUNT(value)",
            }

            if function not in func_map:
                raise ValueError(f"Unknown aggregation function: {function}")

            query = f"SELECT {func_map[function]} FROM metrics WHERE name = ?"
            params: list[Any] = [name]

            if start_time:
                query += " AND timestamp >= ?"
                params.append(start_time)
            if end_time:
                query += " AND timestamp <= ?"
                params.append(end_time)

            cursor = conn.execute(query, params)
            result = cursor.fetchone()[0]
            return result if result is not None else 0.0
        finally:
            conn.close()

    def get_sparkline_data(
        self,
        name: str,
        points: int = 20,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> list[float]:
        """Get data for sparkline visualization.

        Args:
            name: Metric name.
            points: Number of data points.
            start_time: Start timestamp.
            end_time: End timestamp.

        Returns:
            List of values for sparkline.
        """
        metrics = self.query(name, start_time, end_time, limit=points)
        return [m.value for m in reversed(metrics)]

    def prune_old_metrics(self) -> int:
        """Remove metrics older than retention period.

        Returns:
            Number of metrics deleted.
        """
        from datetime import timedelta

        cutoff = (datetime.now(timezone.utc) - timedelta(days=self.retention_days)).isoformat()

        conn = sqlite3.connect(str(self.db_path))
        try:
            cursor = conn.execute(
                "DELETE FROM metrics WHERE timestamp < ?", (cutoff,)
            )
            deleted = cursor.rowcount
            conn.commit()
            logger.info("metrics_pruned", deleted=deleted, retention_days=self.retention_days)
            return deleted
        finally:
            conn.close()

    def get_metric_names(self) -> list[str]:
        """Get list of all metric names.

        Returns:
            List of unique metric names.
        """
        conn = sqlite3.connect(str(self.db_path))
        try:
            cursor = conn.execute("SELECT DISTINCT name FROM metrics ORDER BY name")
            return [row[0] for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_stats(self) -> dict[str, Any]:
        """Get metrics database statistics.

        Returns:
            Statistics dictionary.
        """
        conn = sqlite3.connect(str(self.db_path))
        try:
            cursor = conn.execute("SELECT COUNT(*) FROM metrics")
            total_count = cursor.fetchone()[0]

            cursor = conn.execute("SELECT COUNT(DISTINCT name) FROM metrics")
            unique_names = cursor.fetchone()[0]

            cursor = conn.execute(
                "SELECT timestamp FROM metrics ORDER BY timestamp ASC LIMIT 1"
            )
            oldest = cursor.fetchone()
            oldest_ts = oldest[0] if oldest else None

            cursor = conn.execute(
                "SELECT timestamp FROM metrics ORDER BY timestamp DESC LIMIT 1"
            )
            newest = cursor.fetchone()
            newest_ts = newest[0] if newest else None

            return {
                "total_points": total_count,
                "unique_metrics": unique_names,
                "oldest_timestamp": oldest_ts,
                "newest_timestamp": newest_ts,
                "retention_days": self.retention_days,
            }
        finally:
            conn.close()

    def get_all_metrics(self) -> list[dict[str, Any]]:
        """Get all metrics.

        Returns:
            List of all metric records.
        """
        conn = sqlite3.connect(str(self.db_path))
        try:
            cursor = conn.execute(
                "SELECT name, value, timestamp, tags, metadata FROM metrics ORDER BY timestamp DESC"
            )
            rows = cursor.fetchall()
            
            return [
                {
                    "name": row[0],
                    "value": row[1],
                    "timestamp": row[2],
                    "tags": json.loads(row[3]) if row[3] else {},
                    "metadata": json.loads(row[4]) if row[4] else {},
                }
                for row in rows
            ]
        finally:
            conn.close()


# Global metrics store instance
_metrics_store: MetricsStore | None = None


def get_metrics_store() -> MetricsStore:
    """Get the global metrics store instance.

    Returns:
        Global MetricsStore instance.
    """
    global _metrics_store
    if _metrics_store is None:
        _metrics_store = MetricsStore()
    return _metrics_store


def record_metric(
    name: str,
    value: float,
    tags: dict[str, str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Convenience function to record a metric.

    Args:
        name: Metric name.
        value: Metric value.
        tags: Optional tags.
        metadata: Optional metadata.
    """
    get_metrics_store().record(name, value, tags, metadata)


__all__ = [
    "MetricPoint",
    "MetricsStore",
    "get_metrics_store",
    "record_metric",
]
