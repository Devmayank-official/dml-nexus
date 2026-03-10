"""Task model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class TaskStatus(str, Enum):
    """Task status enumeration."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Task:
    """Task model representing an executable command.

    Attributes:
        id: Task database ID.
        name: Unique task identifier.
        command: Shell command to execute.
        description: Human-readable description.
        timeout: Timeout in seconds.
        retry: Number of retry attempts.
        cwd: Working directory for execution.
        env: Environment variables for task.
        parallel: Whether to run in parallel.
        depends_on: List of task names this task depends on.
        enabled: Whether task is enabled.
        status: Current task status.
        last_run: Last execution timestamp.
        last_duration: Last execution duration in seconds.
        metadata: Additional task metadata.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """

    id: int | None = None
    name: str = ""
    command: str = ""
    description: str = ""
    timeout: int | None = None
    retry: int = 3
    cwd: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    parallel: bool = False
    depends_on: list[str] = field(default_factory=list)
    enabled: bool = True
    status: TaskStatus = TaskStatus.PENDING
    last_run: datetime | None = None
    last_duration: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert task to dictionary.

        Returns:
            Dictionary representation of task.
        """
        return {
            "id": self.id,
            "name": self.name,
            "command": self.command,
            "description": self.description,
            "timeout": self.timeout,
            "retry": self.retry,
            "cwd": self.cwd,
            "env": self.env,
            "parallel": self.parallel,
            "depends_on": self.depends_on,
            "enabled": self.enabled,
            "status": self.status.value,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_duration": self.last_duration,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        """Create task from dictionary.

        Args:
            data: Dictionary with task data.

        Returns:
            Task instance.
        """
        data = data.copy()
        if "last_run" in data and data["last_run"]:
            data["last_run"] = datetime.fromisoformat(data["last_run"])
        if "status" in data:
            data["status"] = TaskStatus(data["status"])
        return cls(**data)

    def is_ready(self) -> bool:
        """Check if task is ready to run.

        Returns:
            True if task can be executed.
        """
        return self.enabled and self.status in (
            TaskStatus.PENDING,
            TaskStatus.FAILED,
        )


@dataclass
class TaskExecution:
    """Represents a task execution record."""

    id: int | None = None
    task_id: int | None = None
    task_name: str = ""
    status: TaskStatus = TaskStatus.PENDING
    exit_code: int | None = None
    output: str = ""
    error: str = ""
    started_at: str | None = None
    completed_at: str | None = None
    duration_ms: float = 0.0
    retry_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "task_id": self.task_id,
            "task_name": self.task_name,
            "status": self.status.value,
            "exit_code": self.exit_code,
            "output": self.output,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "duration_ms": self.duration_ms,
            "retry_count": self.retry_count,
            "metadata": self.metadata,
        }


__all__ = ["Task", "TaskExecution", "TaskStatus"]
