"""Process-related exceptions."""

from __future__ import annotations

from dml_nexus.exceptions.base import DMLNexusBaseException


class ProcessError(DMLNexusBaseException):
    """Base exception for process-related errors.

    Error codes: E4xx
    """

    def __init__(
        self,
        message: str,
        exit_code: int = 3,
        error_code: str = "E400",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class SubprocessError(ProcessError):
    """Exception raised when subprocess execution fails.

    Error codes: E401
    """

    def __init__(
        self,
        message: str = "Subprocess execution failed",
        exit_code: int = 3,
        error_code: str = "E401",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class TaskExecutionError(ProcessError):
    """Exception raised when task execution fails.

    Error codes: E402
    """

    def __init__(
        self,
        message: str = "Task execution failed",
        exit_code: int = 3,
        error_code: str = "E402",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class WorkflowExecutionError(ProcessError):
    """Exception raised when workflow execution fails.

    Error codes: E403
    """

    def __init__(
        self,
        message: str = "Workflow execution failed",
        exit_code: int = 3,
        error_code: str = "E403",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class TimeoutExecutionError(ProcessError):
    """Exception raised when execution times out.

    Error codes: E404
    """

    def __init__(
        self,
        message: str = "Execution timed out",
        exit_code: int = 3,
        error_code: str = "E404",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class ParallelExecutionError(ProcessError):
    """Exception raised when parallel execution fails.

    Error codes: E405
    """

    def __init__(
        self,
        message: str = "Parallel execution failed",
        exit_code: int = 3,
        error_code: str = "E405",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)
