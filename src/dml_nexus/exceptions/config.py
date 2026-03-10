"""Configuration-related exceptions."""

from __future__ import annotations

from dml_nexus.exceptions.base import DMLNexusBaseException


class ConfigError(DMLNexusBaseException):
    """Base exception for configuration-related errors.

    Error codes: E3xx
    """

    def __init__(
        self,
        message: str,
        exit_code: int = 2,
        error_code: str = "E300",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class ValidationError(ConfigError):
    """Exception raised when configuration validation fails.

    Error codes: E301
    """

    def __init__(
        self,
        message: str = "Configuration validation failed",
        exit_code: int = 2,
        error_code: str = "E301",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class SchemaError(ConfigError):
    """Exception raised when configuration schema is invalid.

    Error codes: E302
    """

    def __init__(
        self,
        message: str = "Invalid configuration schema",
        exit_code: int = 2,
        error_code: str = "E302",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class ConfigLoadError(ConfigError):
    """Exception raised when configuration loading fails.

    Error codes: E303
    """

    def __init__(
        self,
        message: str = "Failed to load configuration",
        exit_code: int = 2,
        error_code: str = "E303",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class TemplateError(ConfigError):
    """Exception raised when template rendering fails.

    Error codes: E303
    """

    def __init__(
        self,
        message: str = "Template rendering failed",
        exit_code: int = 2,
        error_code: str = "E303",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class ProfileError(ConfigError):
    """Exception raised when profile operation fails.

    Error codes: E304
    """

    def __init__(
        self,
        message: str = "Profile operation failed",
        exit_code: int = 2,
        error_code: str = "E304",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)


class EncryptionError(ConfigError):
    """Exception raised when encryption/decryption fails.

    Error codes: E305
    """

    def __init__(
        self,
        message: str = "Encryption/decryption failed",
        exit_code: int = 2,
        error_code: str = "E305",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, exit_code, error_code, details)
