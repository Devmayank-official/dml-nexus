"""Network-related exceptions."""

from __future__ import annotations

from dml_nexus.exceptions.base import DMLNexusBaseException


class NetworkError(DMLNexusBaseException):
    """Base exception for network-related errors.

    Error codes: E1xx
    """

    def __init__(
        self,
        message: str,
        exit_code: int = 4,
        error_code: str = "E100",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class TimeoutError(NetworkError):
    """Exception raised when a network operation times out.

    Error codes: E101
    """

    def __init__(
        self,
        message: str = "Operation timed out",
        exit_code: int = 4,
        error_code: str = "E101",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class RateLimitError(NetworkError):
    """Exception raised when rate limit is exceeded.

    Error codes: E102
    """

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        exit_code: int = 4,
        error_code: str = "E102",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class SSRFBlockedError(NetworkError):
    """Exception raised when SSRF protection blocks a request.

    Error codes: E103
    """

    def __init__(
        self,
        message: str = "Request blocked by SSRF protection",
        exit_code: int = 4,
        error_code: str = "E103",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class OfflineError(NetworkError):
    """Exception raised when network is unavailable.

    Error codes: E104
    """

    def __init__(
        self,
        message: str = "Network is unavailable",
        exit_code: int = 4,
        error_code: str = "E104",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class ConnectionError(NetworkError):
    """Exception raised when connection fails.

    Error codes: E105
    """

    def __init__(
        self,
        message: str = "Connection failed",
        exit_code: int = 4,
        error_code: str = "E105",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)
