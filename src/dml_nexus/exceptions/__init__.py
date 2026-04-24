"""Exceptions package - exports all exception classes."""

from __future__ import annotations

from dml_nexus.exceptions.base import DMLNexusBaseException
from dml_nexus.exceptions.config import (
    ConfigError,
    EncryptionError,
    ProfileError,
    SchemaError,
    TemplateError,
    ValidationError,
)
from dml_nexus.exceptions.network import (
    ConnectionError,
    NetworkError,
    OfflineError,
    RateLimitError,
    SSRFBlockedError,
    TimeoutError,
)
from dml_nexus.exceptions.process import (
    ParallelExecutionError,
    ProcessError,
    SubprocessError,
    TaskExecutionError,
    TimeoutExecutionError,
    WorkflowExecutionError,
)
from dml_nexus.exceptions.storage import (
    CorruptionError,
    DatabaseError,
    IntegrityError,
    LockError,
    MigrationError,
    StorageError,
)

__all__ = [
    # Base
    "DMLNexusBaseException",
    # Network
    "NetworkError",
    "TimeoutError",
    "RateLimitError",
    "SSRFBlockedError",
    "OfflineError",
    "ConnectionError",
    # Storage
    "StorageError",
    "MigrationError",
    "IntegrityError",
    "LockError",
    "DatabaseError",
    "CorruptionError",
    # Config
    "ConfigError",
    "ValidationError",
    "SchemaError",
    "TemplateError",
    "ProfileError",
    "EncryptionError",
    # Process
    "ProcessError",
    "SubprocessError",
    "TaskExecutionError",
    "WorkflowExecutionError",
    "TimeoutExecutionError",
    "ParallelExecutionError",
]
