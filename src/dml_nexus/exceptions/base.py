"""Base exception class for DML Nexus: High-Performance Workflow Orchestration Engine."""

from __future__ import annotations


class DMLNexusBaseException(Exception):
    """Base exception for all DML Nexus exceptions.

    All custom exceptions inherit from this class to provide consistent
    error handling, exit codes, and error codes for the error catalog.

    Attributes:
        message: Human-readable error message.
        exit_code: Process exit code for CLI termination.
        error_code: Machine-readable error code for error catalog (e.g., E001).
        details: Optional additional context or debugging information.
    """

    def __init__(
        self,
        message: str,
        exit_code: int = 1,
        error_code: str = "E000",
        details: dict | None = None,
    ) -> None:
        """Initialize the base exception.

        Args:
            message: Human-readable error description.
            exit_code: Exit code to use when terminating the CLI.
            error_code: Unique error code for the error catalog.
            details: Optional dictionary with additional context.
        """
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code
        self.error_code = error_code
        self.details = details or {}

    def __str__(self) -> str:
        """Return formatted error string."""
        return f"[{self.error_code}] {self.message}"

    def to_dict(self) -> dict:
        """Convert exception to dictionary for JSON output."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "exit_code": self.exit_code,
            "details": self.details,
            "type": self.__class__.__name__,
        }


# Alias for backwards compatibility
DMLNexusError = DMLNexusBaseException
