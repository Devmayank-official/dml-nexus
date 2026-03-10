"""Storage-related exceptions."""

from __future__ import annotations

from dml_nexus.exceptions.base import DMLNexusBaseException


class StorageError(DMLNexusBaseException):
    """Base exception for storage-related errors.

    Error codes: E2xx
    """

    def __init__(
        self,
        message: str,
        exit_code: int = 2,
        error_code: str = "E200",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class MigrationError(StorageError):
    """Exception raised when database migration fails.

    Error codes: E201
    """

    def __init__(
        self,
        message: str = "Database migration failed",
        exit_code: int = 2,
        error_code: str = "E201",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class IntegrityError(StorageError):
    """Exception raised when data integrity check fails.

    Error codes: E202
    """

    def __init__(
        self,
        message: str = "Data integrity check failed",
        exit_code: int = 2,
        error_code: str = "E202",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class LockError(StorageError):
    """Exception raised when file/process lock fails.

    Error codes: E203
    """

    def __init__(
        self,
        message: str = "Failed to acquire lock",
        exit_code: int = 2,
        error_code: str = "E203",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class DatabaseError(StorageError):
    """Exception raised when database operation fails.

    Error codes: E204
    """

    def __init__(
        self,
        message: str = "Database operation failed",
        exit_code: int = 2,
        error_code: str = "E204",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class CorruptionError(StorageError):
    """Exception raised when data corruption is detected.

    Error codes: E205
    """

    def __init__(
        self,
        message: str = "Data corruption detected",
        exit_code: int = 2,
        error_code: str = "E205",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)
