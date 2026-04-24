"""State machine for long-running operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable

from transitions import Machine


class OperationState(str, Enum):
    """Operation state enumeration."""

    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class StateMachineConfig:
    """Configuration for state machine."""

    auto_start: bool = False
    allow_retry: bool = True
    max_retries: int = 3
    timeout_seconds: float | None = None
    on_state_change: Callable | None = None


@dataclass
class OperationContext:
    """Context for state machine operation."""

    id: str
    name: str
    state: OperationState = OperationState.PENDING
    retries: int = 0
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class OperationStateMachine:
    """State machine for long-running operations.

    States:
        PENDING -> QUEUED -> RUNNING -> COMPLETED | FAILED | CANCELLED
                          -> PAUSED -> RUNNING

    Supports:
        - Retry on failure
        - Pause/resume
        - Timeout handling
        - State change callbacks
    """

    def __init__(
        self,
        operation_id: str,
        name: str,
        config: StateMachineConfig | None = None,
    ) -> None:
        """Initialize state machine.

        Args:
            operation_id: Unique operation identifier.
            name: Operation name.
            config: Optional state machine configuration.
        """
        self.context = OperationContext(
            id=operation_id,
            name=name,
        )

        self.config = config or StateMachineConfig()

        # Define states
        states = [
            OperationState.PENDING.value,
            OperationState.QUEUED.value,
            OperationState.RUNNING.value,
            OperationState.PAUSED.value,
            OperationState.COMPLETED.value,
            OperationState.FAILED.value,
            OperationState.CANCELLED.value,
        ]

        # Define transitions
        transitions = [
            {"trigger": "queue", "source": OperationState.PENDING.value, "dest": OperationState.QUEUED.value},
            {"trigger": "start", "source": OperationState.QUEUED.value, "dest": OperationState.RUNNING.value},
            {"trigger": "pause", "source": OperationState.RUNNING.value, "dest": OperationState.PAUSED.value},
            {"trigger": "resume", "source": OperationState.PAUSED.value, "dest": OperationState.RUNNING.value},
            {"trigger": "complete", "source": OperationState.RUNNING.value, "dest": OperationState.COMPLETED.value},
            {"trigger": "fail", "source": OperationState.RUNNING.value, "dest": OperationState.FAILED.value},
            {"trigger": "cancel", "source": "*", "dest": OperationState.CANCELLED.value},
            {"trigger": "retry", "source": OperationState.FAILED.value, "dest": OperationState.QUEUED.value},
        ]

        # Add retry transition from FAILED if allowed
        if self.config.allow_retry:
            transitions.append(
                {"trigger": "retry", "source": OperationState.FAILED.value, "dest": OperationState.QUEUED.value},
            )

        # Setup state machine
        self.machine = Machine(
            model=self,
            states=states,
            transitions=transitions,
            initial=OperationState.PENDING.value,
            on_state_change=self._on_state_change,
        )

        # Auto-start if configured
        if self.config.auto_start:
            self.queue()

    def _on_state_change(self) -> None:
        """Handle state change event."""
        self.context.state = OperationState(self.state)

        if self.state == OperationState.RUNNING.value:
            self.context.started_at = datetime.utcnow()
        elif self.state in [
            OperationState.COMPLETED.value,
            OperationState.FAILED.value,
            OperationState.CANCELLED.value,
        ]:
            self.context.completed_at = datetime.utcnow()

        if self.config.on_state_change:
            self.config.on_state_change(self.context)

    def can_retry(self) -> bool:
        """Check if operation can be retried.

        Returns:
            True if retry is allowed and retries not exhausted.
        """
        if not self.config.allow_retry:
            return False
        return self.context.retries < self.config.max_retries

    def retry(self) -> bool:
        """Retry the operation.

        Returns:
            True if retry was successful.
        """
        if not self.can_retry():
            return False

        self.context.retries += 1
        self.context.error = None
        return super().retry()  # type: ignore

    def fail(self, error: str) -> bool:
        """Mark operation as failed.

        Args:
            error: Error message.

        Returns:
            True if transition was successful.
        """
        self.context.error = error
        return super().fail()  # type: ignore

    def get_status(self) -> dict[str, Any]:
        """Get current operation status.

        Returns:
            Dictionary with status information.
        """
        return {
            "id": self.context.id,
            "name": self.context.name,
            "state": self.context.state.value,
            "retries": self.context.retries,
            "error": self.context.error,
            "started_at": self.context.started_at.isoformat() if self.context.started_at else None,
            "completed_at": self.context.completed_at.isoformat() if self.context.completed_at else None,
            "metadata": self.context.metadata,
        }
