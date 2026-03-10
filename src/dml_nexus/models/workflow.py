"""Workflow models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class WorkflowStatus(str, Enum):
    """Workflow status enumeration."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    COMPLETED = "completed"  # Alias for SUCCESS (used in workflow executor)
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class WorkflowStep:
    """Workflow step model.

    Attributes:
        name: Step identifier.
        command: Command to execute.
        description: Step description.
        depends_on: List of step names this step depends on.
        timeout: Timeout in seconds.
        retry: Number of retry attempts (alias for retries).
        retries: Number of retry attempts (preferred name).
        condition: Jinja2 condition for execution (e.g., "{{ build.exit_code }} == 0").
        continue_on_error: Whether to continue on error.
        env: Environment variables for step.
        status: Current step status.
    """

    name: str
    command: str
    description: str = ""
    depends_on: list[str] = field(default_factory=list)
    timeout: int = 300
    retry: int = 0
    retries: int = 0  # Alias for retry
    condition: str | None = None  # Jinja2 condition
    continue_on_error: bool = False
    env: dict[str, str] = field(default_factory=dict)
    status: WorkflowStatus = WorkflowStatus.PENDING

    def __post_init__(self) -> None:
        """Post-initialization to handle retry/retries alias."""
        # Use retries if retry is 0, otherwise use retry
        if self.retries == 0 and self.retry > 0:
            self.retries = self.retry
        elif self.retry == 0 and self.retries > 0:
            self.retry = self.retries

    def to_dict(self) -> dict[str, Any]:
        """Convert step to dictionary."""
        return {
            "name": self.name,
            "command": self.command,
            "description": self.description,
            "depends_on": self.depends_on,
            "timeout": self.timeout,
            "retry": self.retry,
            "retries": self.retries,
            "condition": self.condition,
            "continue_on_error": self.continue_on_error,
            "env": self.env,
            "status": self.status.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkflowStep:
        """Create step from dictionary."""
        data = data.copy()
        if "status" in data:
            data["status"] = WorkflowStatus(data["status"])
        return cls(**data)


@dataclass
class Workflow:
    """Workflow model.

    Attributes:
        id: Workflow database ID.
        name: Workflow identifier.
        description: Workflow description.
        version: Workflow version.
        variables: Workflow variables.
        env: Environment variables.
        steps: List of workflow steps.
        path: Path to workflow file.
        content: Workflow content (JSON).
        on_success: Hooks to run on success.
        on_failure: Hooks to run on failure.
        status: Current workflow status.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
        last_run: Last execution timestamp.
        metadata: Additional metadata.
    """

    id: int | None = None
    name: str = ""
    description: str = ""
    version: str = "0.1.0"
    variables: dict[str, Any] = field(default_factory=dict)
    env: dict[str, str] = field(default_factory=dict)
    steps: list[WorkflowStep] = field(default_factory=list)
    path: str = ""
    content: dict[str, Any] = field(default_factory=dict)
    on_success: list[dict[str, Any]] = field(default_factory=list)
    on_failure: list[dict[str, Any]] = field(default_factory=list)
    status: WorkflowStatus = WorkflowStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_run: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert workflow to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "variables": self.variables,
            "env": self.env,
            "steps": [step.to_dict() for step in self.steps],
            "on_success": self.on_success,
            "on_failure": self.on_failure,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Workflow:
        """Create workflow from dictionary."""
        data = data.copy()
        if "steps" in data:
            data["steps"] = [WorkflowStep.from_dict(step) for step in data["steps"]]
        if "status" in data:
            data["status"] = WorkflowStatus(data["status"])
        if "created_at" in data:
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data:
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        if "last_run" in data and data["last_run"]:
            data["last_run"] = datetime.fromisoformat(data["last_run"])
        return cls(**data)

    def get_step(self, name: str) -> WorkflowStep | None:
        """Get step by name.

        Args:
            name: Step name.

        Returns:
            WorkflowStep or None if not found.
        """
        for step in self.steps:
            if step.name == name:
                return step
        return None


@dataclass
class WorkflowExecution:
    """Represents a workflow execution record."""

    id: int | None = None
    workflow_id: int | None = None
    workflow_name: str = ""
    status: WorkflowStatus = WorkflowStatus.PENDING
    current_step: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    duration_ms: float = 0.0
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "status": self.status.value,
            "current_step": self.current_step,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "duration_ms": self.duration_ms,
            "error": self.error,
            "metadata": self.metadata,
        }


__all__ = ["Workflow", "WorkflowStep", "WorkflowExecution", "WorkflowStatus"]
