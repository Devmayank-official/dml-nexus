"""Dependency Injection Container for CLI commands.

This module provides a typed container for all application services,
enabling type-safe dependency injection throughout the CLI.

Usage:
    container = AppContainer()
    db = container.db  # Type-safe, lazy-loaded
    config = container.config
    repo = container.task_repo
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import structlog

from dml_nexus.config.loader import ConfigLoader
from dml_nexus.config.schema import AppConfig
from dml_nexus.notifications.manager import NotificationManager
from dml_nexus.observability.logging import get_logger
from dml_nexus.plugins.manager import PluginManager
from dml_nexus.services.task_engine import TaskEngine
from dml_nexus.services.workflow_executor import WorkflowExecutor
from dml_nexus.storage.database import Database, init_database
from dml_nexus.storage.plugin_repo import PluginRepository
from dml_nexus.storage.profile_repo import ProfileRepository
from dml_nexus.storage.task_repo import TaskRepository
from dml_nexus.storage.workflow_repo import WorkflowRepository

if TYPE_CHECKING:
    from dml_nexus.cli.middleware.single_instance import SingleInstanceLock

logger = get_logger(__name__)


class AppContainer:
    """Dependency injection container for CLI commands.

    Provides type-safe access to all application services with lazy loading.
    Services are instantiated on first access and cached for the lifetime
    of the container.

    Attributes:
        verbose: Verbose output flag.
        debug: Debug mode flag.
        output_format: Output format (table, json, jsonl, csv, plain).
        profile: Active profile name.
        auto_confirm: Auto-confirm prompts (CI mode).
        no_color: Disable color output.

    Example:
        container = AppContainer()
        container.verbose = True
        container.debug = True

        # Lazy-loaded services
        db = container.db
        config = container.config
        task_repo = container.task_repo

        # Execute task
        result = container.task_engine.execute(task)
    """

    def __init__(self) -> None:
        """Initialize the DI container."""
        # CLI context attributes (set by middleware)
        self.verbose: bool = False
        self.debug: bool = False
        self.output_format: str = "table"
        self.profile: str = "default"
        self.auto_confirm: bool = False
        self.no_color: bool = False

        # Cached services (lazy-loaded)
        self._db: Database | None = None
        self._config: AppConfig | None = None
        self._task_repo: TaskRepository | None = None
        self._workflow_repo: WorkflowRepository | None = None
        self._profile_repo: ProfileRepository | None = None
        self._plugin_repo: PluginRepository | None = None
        self._task_engine: TaskEngine | None = None
        self._workflow_executor: WorkflowExecutor | None = None
        self._notification_manager: NotificationManager | None = None
        self._plugin_manager: PluginManager | None = None
        self._single_instance_lock: SingleInstanceLock | None = None

        # Logger (always available)
        self._logger = get_logger(__name__)

    @property
    def logger(self) -> structlog.BoundLogger:
        """Get logger instance.

        Returns:
            Configured structlog logger.
        """
        return self._logger

    @property
    def db(self) -> Database:
        """Get database instance (lazy-loaded).

        Returns:
            Database instance.
        """
        if self._db is None:
            self._db = init_database()
            self.logger.info("database_initialized")
        return self._db

    @property
    def config(self) -> AppConfig:
        """Get application configuration (lazy-loaded).

        Returns:
            AppConfig instance.
        """
        if self._config is None:
            self._config = ConfigLoader().load()
            self.logger.info("config_loaded")
        return self._config

    @property
    def task_repo(self) -> TaskRepository:
        """Get task repository.

        Returns:
            TaskRepository instance.
        """
        return TaskRepository(self.db)

    @property
    def workflow_repo(self) -> WorkflowRepository:
        """Get workflow repository.

        Returns:
            WorkflowRepository instance.
        """
        return WorkflowRepository(self.db)

    @property
    def profile_repo(self) -> ProfileRepository:
        """Get profile repository.

        Returns:
            ProfileRepository instance.
        """
        return ProfileRepository(self.db)

    @property
    def plugin_repo(self) -> PluginRepository:
        """Get plugin repository.

        Returns:
            PluginRepository instance.
        """
        return PluginRepository(self.db)

    @property
    def task_engine(self) -> TaskEngine:
        """Get task engine.

        Returns:
            TaskEngine instance.
        """
        if self._task_engine is None:
            self._task_engine = TaskEngine()
            self.logger.info("task_engine_initialized")
        return self._task_engine

    @property
    def workflow_executor(self) -> WorkflowExecutor:
        """Get workflow executor.

        Returns:
            WorkflowExecutor instance.
        """
        if self._workflow_executor is None:
            self._workflow_executor = WorkflowExecutor(db=self.db)
            self.logger.info("workflow_executor_initialized")
        return self._workflow_executor

    @property
    def notification_manager(self) -> NotificationManager:
        """Get notification manager.

        Returns:
            NotificationManager instance.
        """
        if self._notification_manager is None:
            self._notification_manager = NotificationManager()
            self.logger.info("notification_manager_initialized")
        return self._notification_manager

    @property
    def plugin_manager(self) -> PluginManager:
        """Get plugin manager.

        Returns:
            PluginManager instance.
        """
        if self._plugin_manager is None:
            self._plugin_manager = PluginManager()
            self.logger.info("plugin_manager_initialized")
        return self._plugin_manager

    @property
    def single_instance_lock(self) -> SingleInstanceLock | None:
        """Get single instance lock.

        Returns:
            SingleInstanceLock instance or None if not acquired.
        """
        return self._single_instance_lock

    @single_instance_lock.setter
    def single_instance_lock(self, lock: SingleInstanceLock) -> None:
        """Set single instance lock.

        Args:
            lock: SingleInstanceLock instance.
        """
        self._single_instance_lock = lock

    def close(self) -> None:
        """Cleanup resources.

        Closes database connections and releases locks.
        Should be called when the application shuts down.
        """
        self.logger.info("container_closing")

        if self._db:
            self._db.close()
            self.logger.info("database_closed")

        if self._single_instance_lock:
            self._single_instance_lock.release()
            self.logger.info("single_instance_lock_released")

        self.logger.info("container_closed")

    def __enter__(self) -> AppContainer:
        """Enter context manager.

        Returns:
            Self.
        """
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit context manager and cleanup.

        Args:
            exc_type: Exception type.
            exc_val: Exception value.
            exc_tb: Exception traceback.
        """
        self.close()


# Global container instance (for backward compatibility)
_container: AppContainer | None = None


def get_container() -> AppContainer:
    """Get the global container instance.

    Returns:
        Global AppContainer instance.
    """
    global _container
    if _container is None:
        _container = AppContainer()
    return _container


def reset_container() -> None:
    """Reset the global container instance.

    Primarily used for testing.
    """
    global _container
    if _container:
        _container.close()
    _container = None


__all__ = [
    "AppContainer",
    "get_container",
    "reset_container",
]
